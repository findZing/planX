"""Pydantic schemas for uploaded MediaAssets."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.schemas.common import ORMModel


class MediaAssetRead(ORMModel):
    """Uploaded image metadata and accessible URL."""

    id: uuid.UUID
    project_id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    url: str
    markdown: str
    created_at: datetime
