"""Async SQLAlchemy repository for KanbanColumns, WorkItems, Subtasks, and DailyLogs."""

from __future__ import annotations

import uuid
from datetime import date
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import KanbanColumn, Subtask, WorkItem, WorkItemDailyLog


class PlanRepository:
    """Data access methods for Kanban Plan entities."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def get_column(self, column_id: uuid.UUID) -> Optional[KanbanColumn]:
        """Fetch a KanbanColumn with its owning Node and WorkItems.

        Args:
            column_id: Target KanbanColumn UUID.

        Returns:
            KanbanColumn instance or None if not found.
        """
        stmt = (
            select(KanbanColumn)
            .where(KanbanColumn.id == column_id)
            .options(
                selectinload(KanbanColumn.node),
                selectinload(KanbanColumn.work_items),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_node_columns(self, node_id: uuid.UUID) -> List[KanbanColumn]:
        """Fetch ordered KanbanColumns belonging to a Node.

        Args:
            node_id: Owning WhiteboardNode UUID.

        Returns:
            List of KanbanColumn instances ordered by position ascending.
        """
        stmt = (
            select(KanbanColumn)
            .where(KanbanColumn.node_id == node_id)
            .order_by(KanbanColumn.position.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_work_item(self, work_item_id: uuid.UUID) -> Optional[WorkItem]:
        """Fetch a WorkItem with project, node, column, subtasks, and daily_logs.

        Args:
            work_item_id: Target WorkItem UUID.

        Returns:
            WorkItem instance or None if not found.
        """
        stmt = (
            select(WorkItem)
            .where(WorkItem.id == work_item_id)
            .options(
                selectinload(WorkItem.project),
                selectinload(WorkItem.node),
                selectinload(WorkItem.column),
                selectinload(WorkItem.subtasks),
                selectinload(WorkItem.daily_logs),
                selectinload(WorkItem.assignee),
                selectinload(WorkItem.created_by),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_project_work_items(self, project_id: uuid.UUID) -> List[WorkItem]:
        """Fetch all WorkItems for a Project with node, column, subtasks, and daily_logs.

        Args:
            project_id: Owning Project UUID.

        Returns:
            Ordered list of WorkItem instances.
        """
        stmt = (
            select(WorkItem)
            .where(WorkItem.project_id == project_id)
            .options(
                selectinload(WorkItem.node),
                selectinload(WorkItem.column),
                selectinload(WorkItem.subtasks),
                selectinload(WorkItem.daily_logs),
                selectinload(WorkItem.assignee),
                selectinload(WorkItem.created_by),
            )
            .order_by(WorkItem.position.asc(), WorkItem.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_active_work_items(self, node_id: uuid.UUID) -> int:
        """Count WorkItems in a Node that have moved out of the Backlog column.

        Args:
            node_id: Owning WhiteboardNode UUID.

        Returns:
            Number of work items in non-backlog columns.
        """
        stmt = (
            select(func.count(WorkItem.id))
            .join(KanbanColumn, WorkItem.column_id == KanbanColumn.id)
            .where(
                WorkItem.node_id == node_id,
                KanbanColumn.system_role != "backlog",
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def count_incomplete_work_items(self, node_id: uuid.UUID) -> int:
        """Count WorkItems in a Node that are not yet in the Done column.

        Args:
            node_id: Owning WhiteboardNode UUID.

        Returns:
            Number of work items outside the 'done' system column.
        """
        stmt = (
            select(func.count(WorkItem.id))
            .join(KanbanColumn, WorkItem.column_id == KanbanColumn.id)
            .where(
                WorkItem.node_id == node_id,
                KanbanColumn.system_role != "done",
            )
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get_subtask(self, subtask_id: uuid.UUID) -> Optional[Subtask]:
        """Fetch a Subtask with its parent WorkItem.

        Args:
            subtask_id: Target Subtask UUID.

        Returns:
            Subtask instance or None if not found.
        """
        stmt = (
            select(Subtask)
            .where(Subtask.id == subtask_id)
            .options(selectinload(Subtask.work_item))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_daily_log(
        self,
        work_item_id: uuid.UUID,
        log_date: date,
    ) -> Optional[WorkItemDailyLog]:
        """Fetch a specific daily log entry for a recurring WorkItem.

        Args:
            work_item_id: Parent WorkItem UUID.
            log_date: Calendar date of the log entry.

        Returns:
            WorkItemDailyLog instance or None if not found.
        """
        stmt = select(WorkItemDailyLog).where(
            WorkItemDailyLog.work_item_id == work_item_id,
            WorkItemDailyLog.log_date == log_date,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
