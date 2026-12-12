"""Domain service for WhiteboardNode CRUD and default Kanban column initialization."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError
from app.models.entities import KanbanColumn, WhiteboardNode
from app.repositories.comment_repo import CommentRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.whiteboard import (
    WhiteboardNodeCreate,
    WhiteboardNodeRead,
    WhiteboardNodeUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.serializers import to_node_read
from app.services.timeline import (
    resolve_date_update,
    validate_node_shrink,
    validate_node_within_project,
)

DEFAULT_COLUMNS = [
    ("Backlog", "backlog", 0),
    ("To Do", "custom", 1),
    ("In Progress", "custom", 2),
    ("Review", "custom", 3),
    ("Done", "done", 4),
]


class WhiteboardNodeService:
    """Business logic for creating, updating, and deleting WhiteboardNodes."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize WhiteboardNodeService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.comment_repo = CommentRepository(session)

    async def create_node(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardNodeCreate,
    ) -> WhiteboardNodeRead:
        """Create a WhiteboardNode inside Project bounds and initialize its 5 Kanban columns.

        Args:
            project_id: Owning Project UUID.
            payload: Node creation payload.

        Returns:
            Serialized WhiteboardNodeRead DTO.

        Raises:
            NotFoundError: If the owning project does not exist.
            TimelineViolationError: If node dates fall outside the Project window.

        Side Effects:
            Inserts the node + 5 default KanbanColumn rows and publishes a 'node:created' event.
        """
        project = await self.project_repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_write(project_id)

        validate_node_within_project(project, payload.start_date, payload.end_date)

        existing_count = await self.whiteboard_repo.count_whiteboard_nodes(project_id)
        if payload.position_x is not None and payload.position_y is not None:
            pos_x, pos_y = payload.position_x, payload.position_y
        else:
            pos_x = 80.0 + (existing_count % 4) * 310.0
            pos_y = 80.0 + (existing_count // 4) * 200.0

        node = WhiteboardNode(
            project_id=project_id,
            title=payload.title.strip(),
            description=payload.description,
            start_date=payload.start_date,
            end_date=payload.end_date,
            shape=payload.shape,
            color=payload.color,
            status="not_started",
            is_plan_completed=False,
            position_x=pos_x,
            position_y=pos_y,
            sort_order=existing_count,
        )
        self.session.add(node)
        await self.session.flush()

        for col_name, role, pos in DEFAULT_COLUMNS:
            self.session.add(
                KanbanColumn(
                    node_id=node.id,
                    name=col_name,
                    system_role=role,
                    position=pos,
                )
            )

        await self.session.commit()
        loaded = await self.whiteboard_repo.get_node(node.id)
        await event_broadcaster.publish("node", "created", str(project_id), str(node.id))
        return to_node_read(loaded or node, 0)

    async def update_node(
        self,
        node_id: uuid.UUID,
        payload: WhiteboardNodeUpdate,
    ) -> WhiteboardNodeRead:
        """Update a WhiteboardNode with strict parent Project and child WorkItem date checks.

        Args:
            node_id: Target WhiteboardNode UUID.
            payload: Partial Node update payload.

        Returns:
            Updated WhiteboardNodeRead DTO.

        Raises:
            NotFoundError: If the node does not exist.
            TimelineViolationError: If updated bounds conflict with Project or WorkItems.

        Side Effects:
            Commits node updates and publishes a 'node:updated' SSE event.
        """
        node = await self.whiteboard_repo.get_node(node_id)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)

        new_start = resolve_date_update(
            node.start_date, payload.start_date, payload.clear_start_date
        )
        new_end = resolve_date_update(
            node.end_date, payload.end_date, payload.clear_end_date
        )

        if new_start != node.start_date or new_end != node.end_date:
            validate_node_shrink(node.project, new_start, new_end, node.work_items)
            node.start_date = new_start
            node.end_date = new_end

        if payload.title is not None:
            node.title = payload.title.strip()
        if payload.description is not None:
            node.description = payload.description
        if payload.shape is not None:
            node.shape = payload.shape
        if payload.color is not None:
            node.color = payload.color
        if payload.position_x is not None:
            node.position_x = payload.position_x
        if payload.position_y is not None:
            node.position_y = payload.position_y
        if payload.width is not None:
            node.width = payload.width
        if payload.height is not None:
            node.height = payload.height
        if payload.sort_order is not None:
            node.sort_order = payload.sort_order

        await self.session.commit()
        comment_count = await self.comment_repo.count_comments_for_target(
            node.project_id, "whiteboard_node", node.id
        )
        await event_broadcaster.publish(
            "node", "updated", str(node.project_id), str(node.id)
        )
        return to_node_read(node, comment_count)

    async def delete_node(self, node_id: uuid.UUID) -> None:
        """Delete a WhiteboardNode along with its 1-1 Kanban Plan and WorkItems.

        Args:
            node_id: Target WhiteboardNode UUID.

        Raises:
            NotFoundError: If the node does not exist.

        Side Effects:
            Deletes child work items first (respecting RESTRICT FK), deletes the node,
            and broadcasts a 'node:deleted' SSE event.
        """
        node = await self.whiteboard_repo.get_node(node_id)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)
        project_id = node.project_id
        for item in list(node.work_items):
            await self.session.delete(item)
        await self.session.flush()
        await self.session.delete(node)
        await self.session.commit()
        await event_broadcaster.publish("node", "deleted", str(project_id), str(node_id))
