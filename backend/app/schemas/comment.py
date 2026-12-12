"""Pydantic schemas for polymorphic Comments."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.auth import UserSummaryRead
from app.schemas.common import CommentAuthorType, CommentTargetType, ORMModel


class CommentCreate(BaseModel):
    """Payload to create a Markdown + Image comment."""

    target_type: CommentTargetType
    target_id: Optional[uuid.UUID] = None
    target_date: Optional[date] = None
    content: str = Field(..., min_length=1)
    author_type: CommentAuthorType = "user"


class CommentUpdate(BaseModel):
    """Payload to edit an existing comment."""

    content: str = Field(..., min_length=1)


class CommentRead(ORMModel):
    """Comment response model."""

    id: uuid.UUID
    project_id: uuid.UUID
    target_type: CommentTargetType
    target_id: Optional[uuid.UUID]
    target_date: Optional[date]
    author_type: CommentAuthorType
    author_id: Optional[uuid.UUID] = None
    author: Optional[UserSummaryRead] = None
    content: str
    created_at: datetime
    updated_at: datetime
