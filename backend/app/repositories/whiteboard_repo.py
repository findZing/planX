"""Async SQLAlchemy repository for Whiteboard nodes, edges, and sticky notes."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import (
    KanbanColumn,
    WhiteboardEdge,
    WhiteboardNode,
    WhiteboardNote,
    WorkItem,
)


class WhiteboardRepository:
    """Data access methods for WhiteboardNode, WhiteboardEdge, and WhiteboardNote."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def count_whiteboard_nodes(self, project_id: uuid.UUID) -> int:
        """Count the number of WhiteboardNodes belonging to a Project.

        Args:
            project_id: Owning Project UUID.

        Returns:
            Total node count in the project.
        """
        stmt = select(func.count(WhiteboardNode.id)).where(
            WhiteboardNode.project_id == project_id
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get_whiteboard_nodes(self, project_id: uuid.UUID) -> List[WhiteboardNode]:
        """Fetch all WhiteboardNodes for a Project with their work items and columns.

        Args:
            project_id: Owning Project UUID.

        Returns:
            Ordered list of WhiteboardNode instances.
        """
        stmt = (
            select(WhiteboardNode)
            .where(WhiteboardNode.project_id == project_id)
            .options(
                selectinload(WhiteboardNode.work_items).selectinload(WorkItem.column),
                selectinload(WhiteboardNode.columns),
            )
            .order_by(WhiteboardNode.sort_order.asc(), WhiteboardNode.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_node(
        self,
        node_id: uuid.UUID,
        with_plan: bool = False,
    ) -> Optional[WhiteboardNode]:
        """Fetch a single WhiteboardNode by ID.

        Args:
            node_id: Target Node UUID.
            with_plan: Whether to eager load columns, work_items, subtasks, and daily_logs.

        Returns:
            WhiteboardNode instance or None if not found.
        """
        stmt = select(WhiteboardNode).where(WhiteboardNode.id == node_id)
        if with_plan:
            stmt = stmt.options(
                selectinload(WhiteboardNode.project),
                selectinload(WhiteboardNode.columns)
                .selectinload(KanbanColumn.work_items)
                .selectinload(WorkItem.subtasks),
                selectinload(WhiteboardNode.columns)
                .selectinload(KanbanColumn.work_items)
                .selectinload(WorkItem.daily_logs),
                selectinload(WhiteboardNode.columns)
                .selectinload(KanbanColumn.work_items)
                .selectinload(WorkItem.assignee),
                selectinload(WhiteboardNode.columns)
                .selectinload(KanbanColumn.work_items)
                .selectinload(WorkItem.created_by),
                selectinload(WhiteboardNode.work_items).selectinload(WorkItem.column),
            )
        else:
            stmt = stmt.options(
                selectinload(WhiteboardNode.project),
                selectinload(WhiteboardNode.work_items).selectinload(WorkItem.column),
            )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_whiteboard_edges(self, project_id: uuid.UUID) -> List[WhiteboardEdge]:
        """Fetch all WhiteboardEdges for a Project ordered by creation time.

        Args:
            project_id: Owning Project UUID.

        Returns:
            List of WhiteboardEdge instances.
        """
        stmt = (
            select(WhiteboardEdge)
            .where(WhiteboardEdge.project_id == project_id)
            .order_by(WhiteboardEdge.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_edge(self, edge_id: uuid.UUID) -> Optional[WhiteboardEdge]:
        """Fetch a single WhiteboardEdge by ID.

        Args:
            edge_id: Target Edge UUID.

        Returns:
            WhiteboardEdge instance or None if not found.
        """
        result = await self.session.execute(
            select(WhiteboardEdge).where(WhiteboardEdge.id == edge_id)
        )
        return result.scalar_one_or_none()

    async def get_whiteboard_notes(self, project_id: uuid.UUID) -> List[WhiteboardNote]:
        """Fetch all WhiteboardNotes for a Project ordered by creation time.

        Args:
            project_id: Owning Project UUID.

        Returns:
            List of WhiteboardNote instances.
        """
        stmt = (
            select(WhiteboardNote)
            .where(WhiteboardNote.project_id == project_id)
            .order_by(WhiteboardNote.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_note(self, note_id: uuid.UUID) -> Optional[WhiteboardNote]:
        """Fetch a single WhiteboardNote by ID.

        Args:
            note_id: Target Note UUID.

        Returns:
            WhiteboardNote instance or None if not found.
        """
        result = await self.session.execute(
            select(WhiteboardNote).where(WhiteboardNote.id == note_id)
        )
        return result.scalar_one_or_none()
