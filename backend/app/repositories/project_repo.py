"""Async SQLAlchemy repository for Project queries."""

from __future__ import annotations

import uuid
from typing import FrozenSet, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import Project, ProjectMember, WorkItem


class ProjectRepository:
    """Data access methods for Project entities."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def list_projects(
        self,
        include_archived: bool = False,
        starred_only: bool = False,
        archived_only: bool = False,
        search: Optional[str] = None,
        sort_by: str = "last_opened",
        user_id: Optional[uuid.UUID] = None,
        allowed_project_ids: Optional[FrozenSet[uuid.UUID]] = None,
    ) -> List[Project]:
        """Query projects scoped to a user's memberships with preloaded preview data.

        Args:
            include_archived: Include archived projects when listing all.
            starred_only: Return only starred active projects.
            archived_only: Return only archived projects.
            search: Optional case-insensitive substring filter on name.
            sort_by: Sort mode ('last_opened', 'updated', 'name').
            user_id: Optional User UUID to restrict results to member projects.
            allowed_project_ids: Optional additional allow-list from scoped MCP tokens.

        Returns:
            Ordered list of Project ORM objects.
        """
        stmt = select(Project).options(
            selectinload(Project.nodes),
            selectinload(Project.edges),
            selectinload(Project.members),
            selectinload(Project.work_items).selectinload(WorkItem.column),
        )
        if user_id is not None:
            stmt = stmt.join(
                ProjectMember, ProjectMember.project_id == Project.id
            ).where(ProjectMember.user_id == user_id)
        if allowed_project_ids is not None:
            if not allowed_project_ids:
                return []
            stmt = stmt.where(Project.id.in_(allowed_project_ids))
        if archived_only:
            stmt = stmt.where(Project.is_archived.is_(True))
        elif not include_archived:
            stmt = stmt.where(Project.is_archived.is_(False))

        if starred_only:
            stmt = stmt.where(Project.is_starred.is_(True))
        if search:
            stmt = stmt.where(Project.name.ilike(f"%{search.strip()}%"))

        if sort_by == "name":
            stmt = stmt.order_by(Project.name.asc())
        elif sort_by == "updated":
            stmt = stmt.order_by(Project.updated_at.desc())
        else:
            stmt = stmt.order_by(Project.last_opened_at.desc())

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_project(
        self,
        project_id: uuid.UUID,
        with_children: bool = False,
    ) -> Optional[Project]:
        """Fetch a single Project by ID.

        Args:
            project_id: Target Project UUID.
            with_children: Whether to eager load nodes, edges, notes, and work_items.

        Returns:
            Project ORM instance or None if not found.
        """
        stmt = select(Project).where(Project.id == project_id)
        if with_children:
            stmt = stmt.options(
                selectinload(Project.nodes),
                selectinload(Project.edges),
                selectinload(Project.notes),
                selectinload(Project.members),
                selectinload(Project.work_items).selectinload(WorkItem.column),
            )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
