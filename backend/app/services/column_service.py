"""Domain service for KanbanColumn CRUD, ordering, and task migration on delete."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.entities import KanbanColumn, utc_now
from app.repositories.plan_repo import PlanRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.plan import (
    KanbanColumnCreate,
    KanbanColumnRead,
    KanbanColumnsReorder,
    KanbanColumnUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.plan_service import PlanService
from app.services.serializers import to_column_read


class ColumnService:
    """Business logic for managing Kanban columns within a Node Plan."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize ColumnService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.plan_repo = PlanRepository(session)
        self.plan_service = PlanService(session, actor)

    async def create_column(
        self,
        node_id: uuid.UUID,
        payload: KanbanColumnCreate,
    ) -> KanbanColumnRead:
        """Insert a custom column strictly between locked Backlog (first) and Done (last).

        Args:
            node_id: Owning WhiteboardNode UUID.
            payload: Column creation payload.

        Returns:
            Serialized KanbanColumnRead DTO.

        Raises:
            NotFoundError: If the owning node does not exist.

        Side Effects:
            Shifts subsequent column positions, commits the new column, and publishes SSE.
        """
        node = await self.whiteboard_repo.get_node(node_id)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)

        columns = await self.plan_repo.get_node_columns(node_id)
        done_col = next((c for c in columns if c.system_role == "done"), None)
        insert_pos = done_col.position if done_col else len(columns)
        if payload.position is not None:
            insert_pos = max(1, min(payload.position, insert_pos))

        for col in columns:
            if col.position >= insert_pos:
                col.position += 1

        new_col = KanbanColumn(
            node_id=node_id,
            name=payload.name.strip(),
            system_role="custom",
            position=insert_pos,
        )
        self.session.add(new_col)
        await self.session.commit()
        await event_broadcaster.publish(
            "column", "created", str(node.project_id), str(new_col.id)
        )
        return to_column_read(new_col)

    async def update_column(
        self,
        column_id: uuid.UUID,
        payload: KanbanColumnUpdate,
    ) -> KanbanColumnRead:
        """Rename an existing Kanban column.

        Args:
            column_id: Target KanbanColumn UUID.
            payload: Column rename payload.

        Returns:
            Updated KanbanColumnRead DTO.

        Raises:
            NotFoundError: If the column does not exist.

        Side Effects:
            Commits the column rename and broadcasts a 'column:updated' SSE event.
        """
        col = await self.plan_repo.get_column(column_id)
        if col is None:
            raise NotFoundError("KanbanColumn", column_id)
        await self.authz.require_write(col.node.project_id)
        col.name = payload.name.strip()
        await self.session.commit()
        await event_broadcaster.publish(
            "column", "updated", str(col.node.project_id), str(col.id)
        )
        return to_column_read(col)

    async def reorder_columns(
        self,
        node_id: uuid.UUID,
        payload: KanbanColumnsReorder,
    ) -> List[KanbanColumnRead]:
        """Reorder custom middle columns while keeping Backlog first (0) and Done last.

        Args:
            node_id: Owning WhiteboardNode UUID.
            payload: Desired order of custom column UUIDs.

        Returns:
            Ordered list of KanbanColumnRead DTOs.

        Raises:
            NotFoundError: If the owning node does not exist.

        Side Effects:
            Persists updated column positions and broadcasts a 'column:reordered' SSE event.
        """
        node = await self.whiteboard_repo.get_node(node_id)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)

        columns = await self.plan_repo.get_node_columns(node_id)
        backlog_col = next((c for c in columns if c.system_role == "backlog"), None)
        done_col = next((c for c in columns if c.system_role == "done"), None)
        custom_by_id = {c.id: c for c in columns if c.system_role == "custom"}

        pos = 0
        if backlog_col:
            backlog_col.position = pos
            pos += 1

        seen: set[uuid.UUID] = set()
        for cid in payload.column_ids:
            if cid in custom_by_id and cid not in seen:
                custom_by_id[cid].position = pos
                pos += 1
                seen.add(cid)

        for cid, col in custom_by_id.items():
            if cid not in seen:
                col.position = pos
                pos += 1

        if done_col:
            done_col.position = pos

        await self.session.commit()
        ordered = sorted(columns, key=lambda c: c.position)
        await event_broadcaster.publish("column", "reordered", str(node.project_id))
        return [to_column_read(c) for c in ordered]

    async def delete_column(
        self,
        column_id: uuid.UUID,
        target_column_id: Optional[uuid.UUID] = None,
    ) -> None:
        """Delete a custom middle column; require target_column_id to migrate existing tasks.

        Args:
            column_id: Column to delete.
            target_column_id: Destination column UUID for migrating tasks if column is non-empty.

        Raises:
            NotFoundError: If the column does not exist.
            ConflictError: If attempting to delete locked Backlog or Done column.
            ValidationError: If column has tasks and no valid target_column_id is provided.

        Side Effects:
            Migrates tasks if needed, deletes the column, normalizes positions,
            recalculates node status, and broadcasts a 'column:deleted' SSE event.
        """
        col = await self.plan_repo.get_column(column_id)
        if col is None:
            raise NotFoundError("KanbanColumn", column_id)
        await self.authz.require_write(col.node.project_id)

        if col.system_role in ("backlog", "done"):
            raise ConflictError(
                f"Cannot delete locked system column '{col.name}'. Only custom middle columns can be deleted."
            )

        if col.work_items:
            if target_column_id is None or target_column_id == column_id:
                raise ValidationError(
                    f"Column '{col.name}' contains {len(col.work_items)} work item(s). Specify target_column_id to migrate them first.",
                    details={"task_count": len(col.work_items)},
                )
            target_col = await self.plan_repo.get_column(target_column_id)
            if target_col is None or target_col.node_id != col.node_id:
                raise ValidationError("target_column_id must belong to the same Node Plan.")

            next_pos = len(target_col.work_items)
            for item in list(sorted(col.work_items, key=lambda w: w.position)):
                item.column = target_col
                item.column_id = target_col.id
                item.position = next_pos
                if target_col.system_role == "done" and item.completed_at is None:
                    item.completed_at = utc_now()
                elif target_col.system_role != "done":
                    item.completed_at = None
                next_pos += 1
            await self.session.flush()

        node = col.node
        project_id = node.project_id
        await self.session.delete(col)
        await self.session.flush()

        remaining = await self.plan_repo.get_node_columns(node.id)
        for idx, c in enumerate(remaining):
            c.position = idx

        await self.plan_service.recalculate_node_status(node)
        await self.session.commit()
        await event_broadcaster.publish(
            "column", "deleted", str(project_id), str(column_id)
        )
