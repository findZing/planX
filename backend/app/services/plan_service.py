"""Domain service for Node Plan overview, status synchronization, and plan completion."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import ConflictError, NotFoundError
from app.models.entities import WhiteboardNode
from app.repositories.comment_repo import CommentRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.plan import NodePlanRead, PlanCompletionResult
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.serializers import to_column_read, to_node_read, to_project_read


class PlanService:
    """Orchestrates Node Plan reads, completion toggles, and WhiteboardNode status sync."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize PlanService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.plan_repo = PlanRepository(session)
        self.comment_repo = CommentRepository(session)

    async def recalculate_node_status(self, node: WhiteboardNode) -> None:
        """Sync WhiteboardNode status from is_plan_completed and WorkItem column positions.

        Rules:
            - 'completed' if is_plan_completed is True.
            - 'in_progress' if at least one WorkItem has left the 'backlog' column.
            - 'not_started' otherwise.

        Args:
            node: Target WhiteboardNode ORM instance to update in-place.
        """
        if node.is_plan_completed:
            node.status = "completed"
            return

        active_count = await self.plan_repo.count_active_work_items(node.id)
        node.status = "in_progress" if active_count > 0 else "not_started"

    async def get_node_plan(self, node_id: uuid.UUID) -> NodePlanRead:
        """Retrieve a Node's 1-1 Kanban Plan including ordered columns and sibling nodes.

        Args:
            node_id: Target WhiteboardNode UUID.

        Returns:
            Complete NodePlanRead payload.

        Raises:
            NotFoundError: If the node or its owning project does not exist.
        """
        actor = self.authz.require_actor()
        node = await self.whiteboard_repo.get_node(node_id, with_plan=True)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_read(node.project_id)

        project = await self.project_repo.get_project(node.project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", node.project_id)

        all_nodes = await self.whiteboard_repo.get_whiteboard_nodes(node.project_id)
        node_comment_counts = await self.comment_repo.count_comments_by_target(
            node.project_id, "whiteboard_node"
        )
        item_comment_counts = await self.comment_repo.count_comments_by_target(
            node.project_id, "work_item"
        )

        ordered_columns = sorted(node.columns, key=lambda c: c.position)
        column_reads = [
            to_column_read(col, list(col.work_items), item_comment_counts)
            for col in ordered_columns
        ]

        return NodePlanRead(
            project=to_project_read(project, current_user_id=actor.user_id),
            node=to_node_read(node, node_comment_counts.get(node.id, 0)),
            all_nodes=[
                to_node_read(n, node_comment_counts.get(n.id, 0)) for n in all_nodes
            ],
            columns=column_reads,
        )

    async def set_node_plan_completion(
        self,
        node_id: uuid.UUID,
        is_completed: bool,
        force: bool = True,
    ) -> PlanCompletionResult:
        """Mark a Node's Plan completed or reopened and sync WhiteboardNode status.

        Args:
            node_id: Target WhiteboardNode UUID.
            is_completed: Desired plan completion state.
            force: When False, reject completion if any tasks are not in Done.

        Returns:
            PlanCompletionResult with updated node and remaining incomplete task count.

        Raises:
            NotFoundError: If the node does not exist.
            ConflictError: If completing with incomplete tasks while force=False.

        Side Effects:
            Commits node status change and broadcasts a 'node:updated' SSE event.
        """
        node = await self.whiteboard_repo.get_node(node_id)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)

        incomplete_count = await self.plan_repo.count_incomplete_work_items(node_id)
        if is_completed and incomplete_count > 0 and not force:
            raise ConflictError(
                f"{incomplete_count} work item(s) are not in Done yet. Confirm with force=true to complete anyway.",
                details={"incomplete_task_count": incomplete_count},
            )

        node.is_plan_completed = is_completed
        await self.recalculate_node_status(node)
        await self.session.commit()

        comment_count = await self.comment_repo.count_comments_for_target(
            node.project_id, "whiteboard_node", node.id
        )
        await event_broadcaster.publish(
            "node", "updated", str(node.project_id), str(node.id)
        )
        return PlanCompletionResult(
            node=to_node_read(node, comment_count),
            incomplete_task_count=incomplete_count,
        )
