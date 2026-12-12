"""Domain service for validating, persisting, and resolving uploaded image MediaAssets."""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import aiofiles
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationError
from app.models.entities import MediaAsset
from app.repositories.media_repo import MediaRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.media import MediaAssetRead
from app.services.authorization_service import AuthorizationService

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


@dataclass(frozen=True)
class ResolvedMediaFile:
    """Validated filesystem location and metadata for serving an uploaded image."""

    path: Path
    content_type: str
    filename: str


class MediaService:
    """Business logic for image uploads and file resolution."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize MediaService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.media_repo = MediaRepository(session)

    async def save_image_upload(
        self,
        project_id: uuid.UUID,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> MediaAssetRead:
        """Validate and persist an uploaded image file to the configured uploads directory.

        Args:
            project_id: Owning Project UUID.
            filename: Original client filename.
            content_type: Uploaded MIME type.
            data: Raw image bytes.

        Returns:
            MediaAssetRead with accessible URL and ready-to-paste Markdown string.

        Raises:
            NotFoundError: If the owning project does not exist.
            ValidationError: If the MIME type is unsupported, empty, or exceeds size limit.

        Side Effects:
            Writes the image bytes to disk and commits a MediaAsset row; cleans up the
            file on disk if the database commit fails.
        """
        project = await self.project_repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_write(project_id)

        if content_type not in ALLOWED_IMAGE_TYPES:
            raise ValidationError(
                f"Unsupported image type '{content_type}'. Allowed: {', '.join(ALLOWED_IMAGE_TYPES.keys())}."
            )

        settings = get_settings()
        if len(data) == 0:
            raise ValidationError("Uploaded image is empty.")
        if len(data) > settings.max_upload_bytes:
            raise ValidationError(
                f"Image exceeds maximum size of {settings.max_upload_size_mb} MB."
            )

        asset_id = uuid.uuid4()
        ext = ALLOWED_IMAGE_TYPES[content_type]
        upload_dir = settings.upload_path
        await asyncio.to_thread(upload_dir.mkdir, parents=True, exist_ok=True)
        disk_path = upload_dir / f"{asset_id}{ext}"

        async with aiofiles.open(disk_path, "wb") as handle:
            await handle.write(data)

        safe_name = Path(filename or f"image{ext}").name[:200]
        asset = MediaAsset(
            id=asset_id,
            project_id=project_id,
            filename=safe_name,
            content_type=content_type,
            size_bytes=len(data),
            storage_path=str(disk_path),
        )
        self.session.add(asset)
        try:
            await self.session.commit()
        except Exception:
            logger.exception(
                "Failed to commit MediaAsset %s; cleaning up uploaded file %s",
                asset_id,
                disk_path,
            )
            await asyncio.to_thread(disk_path.unlink, missing_ok=True)
            raise

        url = f"/api/v1/uploads/{asset.id}"
        return MediaAssetRead(
            id=asset.id,
            project_id=asset.project_id,
            filename=asset.filename,
            content_type=asset.content_type,
            size_bytes=asset.size_bytes,
            url=url,
            markdown=f"![{safe_name}]({url})",
            created_at=asset.created_at,
        )

    async def get_media_asset(self, asset_id: uuid.UUID) -> MediaAsset:
        """Fetch a MediaAsset ORM record or raise NotFoundError.

        Args:
            asset_id: Target MediaAsset UUID.

        Returns:
            MediaAsset ORM entity.

        Raises:
            NotFoundError: If no MediaAsset record matches asset_id.
        """
        asset = await self.media_repo.get_media_asset(asset_id)
        if asset is None:
            raise NotFoundError("MediaAsset", asset_id)
        await self.authz.require_read(asset.project_id)
        return asset

    async def resolve_media_file(self, asset_id: uuid.UUID) -> ResolvedMediaFile:
        """Resolve a MediaAsset ID to an existing file on disk for HTTP streaming.

        Args:
            asset_id: Target MediaAsset UUID.

        Returns:
            ResolvedMediaFile containing the verified Path, content_type, and filename.

        Raises:
            NotFoundError: If the record or the backing file on disk is missing.
        """
        asset = await self.get_media_asset(asset_id)
        file_path = Path(asset.storage_path)
        exists = await asyncio.to_thread(file_path.exists)
        if not exists:
            raise NotFoundError("MediaAsset file", asset_id)
        return ResolvedMediaFile(
            path=file_path,
            content_type=asset.content_type,
            filename=asset.filename,
        )
