"""Domain service for WorkItems, Subtasks, and Daily Recurring completion logs."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError, ValidationError
from app.models.entities import Subtask, WorkItem, WorkItemDailyLog, utc_now
from app.repositories.comment_repo import CommentRepository
from app.repositories.member_repo import MemberRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.plan import (
    DailyLogToggleRequest,
    SubtaskCreate,
    SubtaskRead,
    SubtaskUpdate,
    WorkItemCreate,
    WorkItemMove,
    WorkItemRead,
    WorkItemUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.plan_service import PlanService
from app.services.serializers import to_work_item_read
from app.services.timeline import (
    resolve_date_update,
    validate_work_item_within_bounds,
)


class WorkItemService:
    """Business logic for WorkItems, checklist Subtasks, and Daily Recurring logs."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize WorkItemService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.plan_repo = PlanRepository(session)
        self.comment_repo = CommentRepository(session)
        self.member_repo = MemberRepository(session)
        self.plan_service = PlanService(session, actor)

    async def _validate_assignee(
        self,
        project_id: uuid.UUID,
        assignee_id: Optional[uuid.UUID],
    ) -> Optional[uuid.UUID]:
        """Verify that a non-null assignee_id belongs to the target Project's members."""
        if assignee_id is None:
            return None
        membership = await self.member_repo.get_membership(project_id, assignee_id)
        if membership is None:
            raise ValidationError("Assignee must be an active member of this project.")
        return assignee_id

    async def create_work_item(
        self,
        node_id: uuid.UUID,
        payload: WorkItemCreate,
    ) -> WorkItemRead:
        """Create a WorkItem inside a Node Plan after enforcing strict timeline bounds.

        Args:
            node_id: Owning WhiteboardNode UUID.
            payload: WorkItem creation payload.

        Returns:
            Serialized WorkItemRead DTO.

        Raises:
            NotFoundError: If the owning node does not exist.
            ValidationError: If the node has no columns or column_id is invalid.
            TimelineViolationError: If start_date/due_date violate Node/Project bounds.

        Side Effects:
            Inserts the WorkItem + optional subtasks, updates node status, and publishes SSE.
        """
        actor = self.authz.require_actor()
        node = await self.whiteboard_repo.get_node(node_id, with_plan=False)
        if node is None:
            raise NotFoundError("WhiteboardNode", node_id)
        await self.authz.require_write(node.project_id)

        validated_assignee_id = await self._validate_assignee(
            node.project_id, payload.assignee_id
        )

        validate_work_item_within_bounds(
            node.project, node, payload.start_date, payload.due_date
        )

        columns = await self.plan_repo.get_node_columns(node_id)
        if not columns:
            raise ValidationError("Target WhiteboardNode has no Kanban columns initialized.")

        if payload.column_id is not None:
            target_col = next((c for c in columns if c.id == payload.column_id), None)
            if target_col is None:
                raise ValidationError("column_id does not belong to the specified Node.")
        else:
            target_col = next((c for c in columns if c.system_role == "backlog"), columns[0])

        existing_in_col = [w for w in node.work_items if w.column_id == target_col.id]
        item = WorkItem(
            project_id=node.project_id,
            node_id=node_id,
            column_id=target_col.id,
            assignee_id=validated_assignee_id,
            created_by_id=actor.user_id,
            title=payload.title.strip(),
            description=payload.description,
            priority=payload.priority,
            labels=list(payload.labels),
            start_date=payload.start_date,
            due_date=payload.due_date,
            is_recurring_daily=payload.is_recurring_daily,
            recurrence_status="active",
            position=len(existing_in_col),
            completed_at=utc_now() if target_col.system_role == "done" else None,
        )
        self.session.add(item)
        await self.session.flush()

        for idx, st_title in enumerate(payload.subtasks):
            if st_title.strip():
                self.session.add(
                    Subtask(
                        work_item_id=item.id,
                        title=st_title.strip(),
                        is_completed=False,
                        position=idx,
                    )
                )

        await self.plan_service.recalculate_node_status(node)
        await self.session.commit()

        loaded = await self.plan_repo.get_work_item(item.id)
        await event_broadcaster.publish(
            "work_item", "created", str(node.project_id), str(item.id)
        )
        return to_work_item_read(loaded or item, 0)

    async def update_work_item(
        self,
        work_item_id: uuid.UUID,
        payload: WorkItemUpdate,
    ) -> WorkItemRead:
        """Update a WorkItem including strict timeline checks and daily recurrence state.

        Args:
            work_item_id: Target WorkItem UUID.
            payload: Partial WorkItem update payload.

        Returns:
            Updated WorkItemRead DTO.

        Raises:
            NotFoundError: If the work item does not exist.
            ValidationError: If target column does not belong to the same node.
            TimelineViolationError: If updated dates violate Node/Project bounds.

        Side Effects:
            Commits updates, recalculates node status, and publishes a 'work_item:updated' event.
        """
        item = await self.plan_repo.get_work_item(work_item_id)
        if item is None:
            raise NotFoundError("WorkItem", work_item_id)
        await self.authz.require_write(item.project_id)

        new_start = resolve_date_update(
            item.start_date, payload.start_date, payload.clear_start_date
        )
        new_due = resolve_date_update(
            item.due_date, payload.due_date, payload.clear_due_date
        )

        if new_start != item.start_date or new_due != item.due_date:
            validate_work_item_within_bounds(item.project, item.node, new_start, new_due)
            item.start_date = new_start
            item.due_date = new_due

        if payload.title is not None:
            item.title = payload.title.strip()
        if payload.description is not None:
            item.description = payload.description
        if payload.priority is not None:
            item.priority = payload.priority
        if payload.labels is not None:
            item.labels = list(payload.labels)
        if payload.clear_assignee:
            item.assignee_id = None
        elif payload.assignee_id is not None:
            item.assignee_id = await self._validate_assignee(
                item.project_id, payload.assignee_id
            )

        if payload.column_id is not None and payload.column_id != item.column_id:
            target_col = await self.plan_repo.get_column(payload.column_id)
            if target_col is None or target_col.node_id != item.node_id:
                raise ValidationError(
                    "Target column does not belong to this WorkItem's Node."
                )
            item.column_id = target_col.id
            item.completed_at = utc_now() if target_col.system_role == "done" else None

        if payload.is_recurring_daily is not None:
            item.is_recurring_daily = payload.is_recurring_daily
            if payload.is_recurring_daily and item.recurrence_status != "paused":
                item.recurrence_status = "active"

        if (
            payload.recurrence_status is not None
            and payload.recurrence_status != item.recurrence_status
        ):
            item.recurrence_status = payload.recurrence_status
            item.recurrence_paused_at = (
                utc_now() if payload.recurrence_status == "paused" else None
            )

        await self.session.flush()
        await self.plan_service.recalculate_node_status(item.node)
        await self.session.commit()

        loaded = await self.plan_repo.get_work_item(item.id)
        comment_count = await self.comment_repo.count_comments_for_target(
            item.project_id, "work_item", item.id
        )
        await event_broadcaster.publish(
            "work_item", "updated", str(item.project_id), str(item.id)
        )
        return to_work_item_read(loaded or item, comment_count)

    async def move_work_item(
        self,
        work_item_id: uuid.UUID,
        payload: WorkItemMove,
    ) -> WorkItemRead:
        """Move a WorkItem across Kanban columns and re-index positions cleanly.

        Args:
            work_item_id: Target WorkItem UUID.
            payload: Destination column UUID and target position index.

        Returns:
            Updated WorkItemRead DTO.

        Raises:
            NotFoundError: If the work item does not exist.
            ValidationError: If target_column_id does not belong to the same Node Plan.

        Side Effects:
            Re-indexes affected columns, recalculates node status, and publishes SSE.
        """
        item = await self.plan_repo.get_work_item(work_item_id)
        if item is None:
            raise NotFoundError("WorkItem", work_item_id)
        await self.authz.require_write(item.project_id)

        target_col = await self.plan_repo.get_column(payload.target_column_id)
        if target_col is None or target_col.node_id != item.node_id:
            raise ValidationError("target_column_id must belong to the same Node Plan.")

        old_col_id = item.column_id
        siblings = [
            w
            for w in sorted(target_col.work_items, key=lambda x: x.position)
            if w.id != item.id
        ]
        clamped_pos = max(0, min(payload.position, len(siblings)))
        siblings.insert(clamped_pos, item)

        item.column_id = target_col.id
        item.completed_at = utc_now() if target_col.system_role == "done" else None
        for idx, sibling in enumerate(siblings):
            sibling.position = idx

        if old_col_id != target_col.id:
            old_col = await self.plan_repo.get_column(old_col_id)
            if old_col is not None:
                rem = [
                    w
                    for w in sorted(old_col.work_items, key=lambda x: x.position)
                    if w.id != item.id
                ]
                for idx, w in enumerate(rem):
                    w.position = idx

        await self.session.flush()
        await self.plan_service.recalculate_node_status(item.node)
        await self.session.commit()

        loaded = await self.plan_repo.get_work_item(item.id)
        comment_count = await self.comment_repo.count_comments_for_target(
            item.project_id, "work_item", item.id
        )
        await event_broadcaster.publish(
            "work_item", "moved", str(item.project_id), str(item.id)
        )
        return to_work_item_read(loaded or item, comment_count)

    async def delete_work_item(self, work_item_id: uuid.UUID) -> None:
        """Delete a WorkItem and recalculate its parent Node's status.

        Args:
            work_item_id: Target WorkItem UUID.

        Raises:
            NotFoundError: If the work item does not exist.

        Side Effects:
            Deletes the work item, syncs node status, and publishes 'work_item:deleted'.
        """
        item = await self.plan_repo.get_work_item(work_item_id)
        if item is None:
            raise NotFoundError("WorkItem", work_item_id)
        await self.authz.require_write(item.project_id)
        node = item.node
        project_id = item.project_id
        await self.session.delete(item)
        await self.session.flush()
        await self.plan_service.recalculate_node_status(node)
        await self.session.commit()
        await event_broadcaster.publish(
            "work_item", "deleted", str(project_id), str(work_item_id)
        )

    async def toggle_daily_log(
        self,
        work_item_id: uuid.UUID,
        payload: DailyLogToggleRequest,
    ) -> WorkItemRead:
        """Mark a Daily Recurring WorkItem completed or uncompleted on a specific date.

        Args:
            work_item_id: Target recurring WorkItem UUID.
            payload: Date and desired completion flag.

        Returns:
            Updated WorkItemRead DTO with refreshed daily_logs.

        Raises:
            NotFoundError: If the work item does not exist.
            ValidationError: If the work item is not marked as recurring daily.
            TimelineViolationError: If log_date falls outside Node/Project bounds.

        Side Effects:
            Upserts a WorkItemDailyLog row and broadcasts a 'work_item:updated' event.
        """
        item = await self.plan_repo.get_work_item(work_item_id)
        if item is None:
            raise NotFoundError("WorkItem", work_item_id)
        await self.authz.require_write(item.project_id)
        if not item.is_recurring_daily:
            raise ValidationError(
                "Daily logs are only supported for Daily Recurring WorkItems."
            )

        validate_work_item_within_bounds(
            item.project, item.node, payload.log_date, payload.log_date
        )

        existing = await self.plan_repo.get_daily_log(work_item_id, payload.log_date)
        if existing is None:
            self.session.add(
                WorkItemDailyLog(
                    work_item_id=work_item_id,
                    log_date=payload.log_date,
                    is_completed=payload.is_completed,
                    completed_at=utc_now() if payload.is_completed else None,
                )
            )
        else:
            existing.is_completed = payload.is_completed
            existing.completed_at = utc_now() if payload.is_completed else None

        await self.session.commit()
        loaded = await self.plan_repo.get_work_item(work_item_id)
        comment_count = await self.comment_repo.count_comments_for_target(
            item.project_id, "work_item", work_item_id
        )
        await event_broadcaster.publish(
            "work_item", "updated", str(item.project_id), str(work_item_id)
        )
        return to_work_item_read(loaded or item, comment_count)

    async def create_subtask(
        self,
        work_item_id: uuid.UUID,
        payload: SubtaskCreate,
    ) -> SubtaskRead:
        """Add a checklist subtask to a WorkItem.

        Args:
            work_item_id: Parent WorkItem UUID.
            payload: Subtask creation payload.

        Returns:
            Serialized SubtaskRead DTO.

        Raises:
            NotFoundError: If the parent work item does not exist.

        Side Effects:
            Inserts a Subtask row and publishes a 'work_item:updated' SSE event.
        """
        item = await self.plan_repo.get_work_item(work_item_id)
        if item is None:
            raise NotFoundError("WorkItem", work_item_id)
        await self.authz.require_write(item.project_id)
        subtask = Subtask(
            work_item_id=work_item_id,
            title=payload.title.strip(),
            is_completed=payload.is_completed,
            position=len(item.subtasks),
        )
        self.session.add(subtask)
        await self.session.commit()
        await event_broadcaster.publish(
            "work_item", "updated", str(item.project_id), str(work_item_id)
        )
        return SubtaskRead.model_validate(subtask)

    async def update_subtask(
        self,
        subtask_id: uuid.UUID,
        payload: SubtaskUpdate,
    ) -> SubtaskRead:
        """Update a subtask's title, completion state, or position.

        Args:
            subtask_id: Target Subtask UUID.
            payload: Partial subtask update payload.

        Returns:
            Updated SubtaskRead DTO.

        Raises:
            NotFoundError: If the subtask does not exist.

        Side Effects:
            Commits subtask updates and publishes a 'work_item:updated' SSE event.
        """
        subtask = await self.plan_repo.get_subtask(subtask_id)
        if subtask is None:
            raise NotFoundError("Subtask", subtask_id)
        await self.authz.require_write(subtask.work_item.project_id)
        if payload.title is not None:
            subtask.title = payload.title.strip()
        if payload.is_completed is not None:
            subtask.is_completed = payload.is_completed
        if payload.position is not None:
            subtask.position = payload.position
        await self.session.commit()
        await event_broadcaster.publish(
            "work_item",
            "updated",
            str(subtask.work_item.project_id),
            str(subtask.work_item_id),
        )
        return SubtaskRead.model_validate(subtask)

    async def delete_subtask(self, subtask_id: uuid.UUID) -> None:
        """Delete a subtask from its parent WorkItem.

        Args:
            subtask_id: Target Subtask UUID.

        Raises:
            NotFoundError: If the subtask does not exist.

        Side Effects:
            Deletes the subtask and publishes a 'work_item:updated' SSE event.
        """
        subtask = await self.plan_repo.get_subtask(subtask_id)
        if subtask is None:
            raise NotFoundError("Subtask", subtask_id)
        await self.authz.require_write(subtask.work_item.project_id)
        project_id = subtask.work_item.project_id
        work_item_id = subtask.work_item_id
        await self.session.delete(subtask)
        await self.session.commit()
        await event_broadcaster.publish(
            "work_item", "updated", str(project_id), str(work_item_id)
        )
