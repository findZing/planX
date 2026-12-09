"""Async SQLAlchemy repository for uploaded MediaAssets."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import MediaAsset


class MediaRepository:
    """Data access methods for MediaAsset entities."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def get_media_asset(self, asset_id: uuid.UUID) -> Optional[MediaAsset]:
        """Fetch a MediaAsset by ID.

        Args:
            asset_id: Target MediaAsset UUID.

        Returns:
            MediaAsset instance or None if not found.
        """
        result = await self.session.execute(
            select(MediaAsset).where(MediaAsset.id == asset_id)
        )
        return result.scalar_one_or_none()
