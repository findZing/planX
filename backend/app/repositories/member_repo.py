"""Async SQLAlchemy repository for ProjectMember RBAC queries."""

from __future__ import annotations

import uuid
from typing import List, Optional, Set

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import Project, ProjectMember


class MemberRepository:
    """Data access methods for ProjectMember role lookups and project access sets."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def get_membership(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Optional[ProjectMember]:
        """Fetch a specific user's membership record on a Project.

        Args:
            project_id: Target Project UUID.
            user_id: Target User UUID.

        Returns:
            ProjectMember with user eager-loaded, or None if not a member.
        """
        stmt = (
            select(ProjectMember)
            .where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
            .options(selectinload(ProjectMember.user))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_project_members(self, project_id: uuid.UUID) -> List[ProjectMember]:
        """List all members of a Project ordered by join timestamp.

        Args:
            project_id: Target Project UUID.

        Returns:
            Ordered list of ProjectMember instances with eager-loaded User.
        """
        stmt = (
            select(ProjectMember)
            .where(ProjectMember.project_id == project_id)
            .options(selectinload(ProjectMember.user))
            .order_by(ProjectMember.joined_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_project_member_user_ids(self, project_id: uuid.UUID) -> Set[uuid.UUID]:
        """Return the set of User UUIDs that belong to a Project (used for SSE isolation).

        Args:
            project_id: Target Project UUID.

        Returns:
            Set of member User UUIDs.
        """
        stmt = select(ProjectMember.user_id).where(ProjectMember.project_id == project_id)
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def list_user_project_ids(self, user_id: uuid.UUID) -> Set[uuid.UUID]:
        """Return all Project UUIDs that a user is a member of.

        Args:
            user_id: Target User UUID.

        Returns:
            Set of accessible Project UUIDs.
        """
        stmt = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def count_project_owners(self, project_id: uuid.UUID) -> int:
        """Count how many members hold the 'owner' role on a Project.

        Args:
            project_id: Target Project UUID.

        Returns:
            Owner count.
        """
        stmt = select(func.count(ProjectMember.id)).where(
            ProjectMember.project_id == project_id,
            ProjectMember.role == "owner",
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def list_unowned_projects(self) -> List[Project]:
        """List all Projects that currently have zero ProjectMember rows (legacy v1 projects).

        Returns:
            List of unowned Project instances.
        """
        subq = select(ProjectMember.project_id).distinct()
        stmt = select(Project).where(Project.id.not_in(subq))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
