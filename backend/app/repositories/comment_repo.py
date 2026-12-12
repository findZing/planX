"""Async SQLAlchemy repository for polymorphic Comments."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import Comment


class CommentRepository:
    """Data access methods for Comment entities and comment count aggregations."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def list_comments(
        self,
        project_id: uuid.UUID,
        target_type: str,
        target_id: Optional[uuid.UUID] = None,
        target_date: Optional[date] = None,
    ) -> List[Comment]:
        """List comments for a specific WhiteboardNode, WorkItem, or CalendarDay.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node', 'work_item', 'calendar_day').
            target_id: Target entity UUID (for node or work_item comments).
            target_date: Target calendar date (for calendar_day comments).

        Returns:
            Chronologically ordered list of Comment instances.
        """
        stmt = (
            select(Comment)
            .where(
                Comment.project_id == project_id,
                Comment.target_type == target_type,
            )
            .options(selectinload(Comment.author))
        )
        if target_type == "calendar_day":
            stmt = stmt.where(Comment.target_date == target_date)
        else:
            stmt = stmt.where(Comment.target_id == target_id)
        stmt = stmt.order_by(Comment.created_at.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_comment(self, comment_id: uuid.UUID) -> Optional[Comment]:
        """Fetch a Comment by ID.

        Args:
            comment_id: Target Comment UUID.

        Returns:
            Comment instance or None if not found.
        """
        result = await self.session.execute(
            select(Comment)
            .where(Comment.id == comment_id)
            .options(selectinload(Comment.author))
        )
        return result.scalar_one_or_none()

    async def count_comments_for_target(
        self,
        project_id: uuid.UUID,
        target_type: str,
        target_id: uuid.UUID,
    ) -> int:
        """Count comments attached to a single WhiteboardNode or WorkItem.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node' or 'work_item').
            target_id: Target entity UUID.

        Returns:
            Number of comments on the specified entity.
        """
        stmt = select(func.count(Comment.id)).where(
            Comment.project_id == project_id,
            Comment.target_type == target_type,
            Comment.target_id == target_id,
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def count_comments_by_target(
        self,
        project_id: uuid.UUID,
        target_type: str,
    ) -> Dict[uuid.UUID, int]:
        """Aggregate comment counts per target_id for nodes or work items in a Project.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node' or 'work_item').

        Returns:
            Mapping from target_id UUID to comment count.
        """
        stmt = (
            select(Comment.target_id, func.count(Comment.id))
            .where(
                Comment.project_id == project_id,
                Comment.target_type == target_type,
                Comment.target_id.is_not(None),
            )
            .group_by(Comment.target_id)
        )
        result = await self.session.execute(stmt)
        return {row[0]: int(row[1]) for row in result.all() if row[0] is not None}

    async def count_calendar_day_comments(
        self,
        project_id: uuid.UUID,
        start_date: date,
        end_date: date,
    ) -> List[Tuple[date, int]]:
        """Aggregate comment counts per calendar date inside a date range.

        Args:
            project_id: Owning Project UUID.
            start_date: Inclusive range start date.
            end_date: Inclusive range end date.

        Returns:
            List of (target_date, count) tuples sorted ascending by date.
        """
        stmt = (
            select(Comment.target_date, func.count(Comment.id))
            .where(
                Comment.project_id == project_id,
                Comment.target_type == "calendar_day",
                Comment.target_date >= start_date,
                Comment.target_date <= end_date,
            )
            .group_by(Comment.target_date)
            .order_by(Comment.target_date.asc())
        )
        result = await self.session.execute(stmt)
        return [(row[0], int(row[1])) for row in result.all() if row[0] is not None]
