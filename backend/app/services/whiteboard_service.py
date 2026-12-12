"""Domain service for Whiteboard canvas reads, batch positioning, and DAG auto-layout."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError
from app.models.entities import utc_now
from app.repositories.comment_repo import CommentRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.whiteboard import (
    NodePositionsBatchUpdate,
    WhiteboardEdgeRead,
    WhiteboardNodeRead,
    WhiteboardNoteRead,
    WhiteboardRead,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.layout import compute_dag_layout
from app.services.serializers import to_node_read, to_project_read


class WhiteboardService:
    """Canvas-level operations for a Project's Whiteboard."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize WhiteboardService with an async database session and actor context.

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

    async def get_whiteboard(self, project_id: uuid.UUID) -> WhiteboardRead:
        """Return full Whiteboard state (project, nodes, edges, notes) with progress and comments.

        Args:
            project_id: Target Project UUID.

        Returns:
            WhiteboardRead payload for rendering the React Flow canvas.

        Raises:
            NotFoundError: If the project does not exist.

        Side Effects:
            Updates project.last_opened_at timestamp.
        """
        actor = self.authz.require_actor()
        project = await self.project_repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_read(project_id)

        project.last_opened_at = utc_now()
        await self.session.commit()

        nodes = await self.whiteboard_repo.get_whiteboard_nodes(project_id)
        edges = sorted(project.edges, key=lambda e: e.created_at)
        notes = sorted(project.notes, key=lambda nt: nt.created_at)
        comment_counts = await self.comment_repo.count_comments_by_target(
            project_id, "whiteboard_node"
        )

        return WhiteboardRead(
            project=to_project_read(project, current_user_id=actor.user_id),
            nodes=[to_node_read(n, comment_counts.get(n.id, 0)) for n in nodes],
            edges=[WhiteboardEdgeRead.model_validate(e) for e in edges],
            notes=[WhiteboardNoteRead.model_validate(nt) for nt in notes],
        )

    async def batch_update_node_positions(
        self,
        project_id: uuid.UUID,
        payload: NodePositionsBatchUpdate,
    ) -> List[WhiteboardNodeRead]:
        """Persist dragged node positions in a single transaction.

        Args:
            project_id: Owning Project UUID.
            payload: Batch of (id, position_x, position_y) updates.

        Returns:
            Updated list of WhiteboardNodeRead items.

        Side Effects:
            Commits coordinate updates and broadcasts a 'whiteboard:layout' SSE event.
        """
        await self.authz.require_write(project_id)
        nodes = await self.whiteboard_repo.get_whiteboard_nodes(project_id)
        by_id = {n.id: n for n in nodes}
        for item in payload.positions:
            node = by_id.get(item.id)
            if node is not None:
                node.position_x = item.position_x
                node.position_y = item.position_y
        await self.session.commit()
        counts = await self.comment_repo.count_comments_by_target(
            project_id, "whiteboard_node"
        )
        await event_broadcaster.publish("whiteboard", "layout", str(project_id))
        return [to_node_read(n, counts.get(n.id, 0)) for n in nodes]

    async def auto_layout_whiteboard(
        self,
        project_id: uuid.UUID,
        direction: str = "LR",
    ) -> List[WhiteboardNodeRead]:
        """Arrange WhiteboardNodes using Kahn topological layering and persist coordinates.

        Args:
            project_id: Target Project UUID.
            direction: Layout direction ('LR' or 'TB').

        Returns:
            Updated list of WhiteboardNodeRead with arranged coordinates.

        Side Effects:
            Updates node positions and sort_order in DB and broadcasts a layout SSE event.
        """
        await self.authz.require_write(project_id)
        nodes = await self.whiteboard_repo.get_whiteboard_nodes(project_id)
        if not nodes:
            return []

        edges = await self.whiteboard_repo.get_whiteboard_edges(project_id)
        layout_positions = compute_dag_layout(nodes, edges, direction=direction)
        by_id = {n.id: n for n in nodes}

        for pos in layout_positions:
            node = by_id[pos.node_id]
            node.position_x = pos.position_x
            node.position_y = pos.position_y
            node.sort_order = pos.sort_order

        await self.session.commit()
        counts = await self.comment_repo.count_comments_by_target(
            project_id, "whiteboard_node"
        )
        await event_broadcaster.publish("whiteboard", "layout", str(project_id))
        return [to_node_read(n, counts.get(n.id, 0)) for n in nodes]
