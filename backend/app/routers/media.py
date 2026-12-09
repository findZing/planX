"""REST API v1 endpoints for Media image uploads and file serving."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse

from app.routers.deps import get_service
from app.schemas.media import MediaAssetRead
from app.services.planx_service import PlanXService

router = APIRouter(tags=["media"])


@router.post(
    "/projects/{project_id}/uploads/images",
    response_model=MediaAssetRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_image(
    project_id: uuid.UUID,
    file: UploadFile = File(...),
    service: PlanXService = Depends(get_service),
) -> MediaAssetRead:
    """Upload an image for Markdown embedding in Notes, Descriptions, or Comments.

    Args:
        project_id: Owning Project UUID.
        file: Multipart uploaded image file.
        service: Request-scoped PlanXService dependency.

    Returns:
        MediaAssetRead metadata with accessible URL and Markdown snippet.
    """
    raw_bytes = await file.read()
    return await service.save_image_upload(
        project_id=project_id,
        filename=file.filename or "image.png",
        content_type=file.content_type or "application/octet-stream",
        data=raw_bytes,
    )


@router.get("/uploads/{asset_id}")
async def get_uploaded_image(
    asset_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> FileResponse:
    """Serve an uploaded image asset by ID.

    Args:
        asset_id: Target MediaAsset UUID.
        service: Request-scoped PlanXService dependency.

    Returns:
        FileResponse streaming the stored image file.
    """
    resolved = await service.resolve_media_file(asset_id)
    return FileResponse(
        path=resolved.path,
        media_type=resolved.content_type,
        filename=resolved.filename,
    )
