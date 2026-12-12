"""Pydantic schemas for Project endpoints and Home mini-previews."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, ProjectRole, ProjectStatus


class MiniNodePreview(BaseModel):
    """Lightweight node coordinates for Home card SVG mini-preview."""

    id: uuid.UUID
    position_x: float
    position_y: float
    shape: str
    status: str


class MiniEdgePreview(BaseModel):
    """Lightweight edge endpoints for Home card SVG mini-preview."""

    source_node_id: uuid.UUID
    target_node_id: uuid.UUID


class ProjectCreate(BaseModel):
    """Payload to create a new Project."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ProjectUpdate(BaseModel):
    """Payload to update an existing Project."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    clear_start_date: bool = False
    clear_end_date: bool = False
    is_starred: Optional[bool] = None
    is_archived: Optional[bool] = None
    viewport_x: Optional[float] = None
    viewport_y: Optional[float] = None
    viewport_zoom: Optional[float] = None


class ProjectRead(ORMModel):
    """Project summary returned in list and detail endpoints."""

    id: uuid.UUID
    name: str
    description: str
    status: ProjectStatus
    start_date: Optional[date]
    end_date: Optional[date]
    completed_at: Optional[datetime]
    is_starred: bool
    is_archived: bool
    viewport_x: float
    viewport_y: float
    viewport_zoom: float
    last_opened_at: datetime
    created_at: datetime
    updated_at: datetime
    total_nodes: int = 0
    completed_nodes: int = 0
    total_tasks: int = 0
    completed_tasks: int = 0
    preview_nodes: List[MiniNodePreview] = Field(default_factory=list)
    preview_edges: List[MiniEdgePreview] = Field(default_factory=list)
    current_user_role: Optional[ProjectRole] = None
    member_count: int = 0
