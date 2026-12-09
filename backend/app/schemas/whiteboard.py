"""Pydantic schemas for Whiteboard nodes, edges, notes, and auto-layout."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.common import EdgeLineStyle, NodeShape, NodeStatus, ORMModel
from app.schemas.project import ProjectRead


class WhiteboardNodeCreate(BaseModel):
    """Payload to create a WhiteboardNode (auto-initializes 5 Kanban columns)."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    shape: NodeShape = "rectangle"
    color: str = "monochrome"
    position_x: Optional[float] = None
    position_y: Optional[float] = None


class WhiteboardNodeUpdate(BaseModel):
    """Payload to update a WhiteboardNode."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    clear_start_date: bool = False
    clear_end_date: bool = False
    shape: Optional[NodeShape] = None
    color: Optional[str] = None
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    sort_order: Optional[int] = None


class WhiteboardNodeRead(ORMModel):
    """WhiteboardNode response with task progress and comment counts."""

    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str
    start_date: Optional[date]
    end_date: Optional[date]
    shape: NodeShape
    color: str
    status: NodeStatus
    is_plan_completed: bool
    position_x: float
    position_y: float
    width: Optional[float]
    height: Optional[float]
    sort_order: int
    total_tasks: int = 0
    done_tasks: int = 0
    comment_count: int = 0
    created_at: datetime
    updated_at: datetime


class NodePositionItem(BaseModel):
    """Single node position entry for batch drag updates."""

    id: uuid.UUID
    position_x: float
    position_y: float


class NodePositionsBatchUpdate(BaseModel):
    """Batch update payload for node positions after canvas drag."""

    positions: List[NodePositionItem]


class WhiteboardEdgeCreate(BaseModel):
    """Payload to connect two WhiteboardNodes with a directed edge."""

    source_node_id: uuid.UUID
    target_node_id: uuid.UUID
    source_handle: Optional[str] = None
    target_handle: Optional[str] = None
    label: str = ""
    line_style: EdgeLineStyle = "solid"


class WhiteboardEdgeUpdate(BaseModel):
    """Payload to update an edge's label or line style."""

    label: Optional[str] = None
    line_style: Optional[EdgeLineStyle] = None


class WhiteboardEdgeRead(ORMModel):
    """WhiteboardEdge response model."""

    id: uuid.UUID
    project_id: uuid.UUID
    source_node_id: uuid.UUID
    target_node_id: uuid.UUID
    source_handle: Optional[str]
    target_handle: Optional[str]
    label: str
    line_style: EdgeLineStyle
    created_at: datetime
    updated_at: datetime


class WhiteboardNoteCreate(BaseModel):
    """Payload to create a freeform Markdown + Image sticky note."""

    content: str = ""
    color: str = "warm_yellow"
    position_x: float = 120.0
    position_y: float = 340.0
    width: float = 260.0
    height: float = 200.0


class WhiteboardNoteUpdate(BaseModel):
    """Payload to update a sticky note."""

    content: Optional[str] = None
    color: Optional[str] = None
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None


class WhiteboardNoteRead(ORMModel):
    """WhiteboardNote response model."""

    id: uuid.UUID
    project_id: uuid.UUID
    content: str
    color: str
    position_x: float
    position_y: float
    width: float
    height: float
    created_at: datetime
    updated_at: datetime


class WhiteboardRead(BaseModel):
    """Complete Whiteboard payload for a Project."""

    project: ProjectRead
    nodes: List[WhiteboardNodeRead]
    edges: List[WhiteboardEdgeRead]
    notes: List[WhiteboardNoteRead]


class AutoLayoutRequest(BaseModel):
    """Request body for DAG auto-layout."""

    direction: Literal["LR", "TB"] = "LR"
