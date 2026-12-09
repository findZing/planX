"""Backward-compatible facade combining all domain repositories."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.comment_repo import CommentRepository
from app.repositories.media_repo import MediaRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository


class PlanXRepository(
    ProjectRepository,
    WhiteboardRepository,
    PlanRepository,
    CommentRepository,
    MediaRepository,
):
    """Unified repository facade preserving backward compatibility across all domains."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the unified repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession shared across all domain queries.
        """
        self.session = session
