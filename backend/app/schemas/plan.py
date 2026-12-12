"""Pydantic schemas for Kanban Plan, WorkItems, Subtasks, and Daily Logs."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.auth import UserSummaryRead
from app.schemas.common import ColumnRole, ORMModel, RecurrenceStatus, WorkItemPriority
from app.schemas.project import ProjectRead
from app.schemas.whiteboard import WhiteboardNodeRead


class SubtaskCreate(BaseModel):
    """Payload to add a subtask under a WorkItem."""

    title: str = Field(..., min_length=1, max_length=255)
    is_completed: bool = False


class SubtaskUpdate(BaseModel):
    """Payload to update a subtask."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    is_completed: Optional[bool] = None
    position: Optional[int] = None


class SubtaskRead(ORMModel):
    """Subtask response model."""

    id: uuid.UUID
    work_item_id: uuid.UUID
    title: str
    is_completed: bool
    position: int


class WorkItemDailyLogRead(ORMModel):
    """Per-day completion entry for a Daily Recurring WorkItem."""

    id: uuid.UUID
    work_item_id: uuid.UUID
    log_date: date
    is_completed: bool
    completed_at: Optional[datetime]


class WorkItemCreate(BaseModel):
    """Payload to create a WorkItem inside a Node's Kanban Plan."""

    title: str = Field(..., min_length=1, max_length=255)
    column_id: Optional[uuid.UUID] = None
    description: str = ""
    priority: WorkItemPriority = "medium"
    labels: List[str] = Field(default_factory=list)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    is_recurring_daily: bool = False
    assignee_id: Optional[uuid.UUID] = None
    subtasks: List[str] = Field(default_factory=list)


class WorkItemUpdate(BaseModel):
    """Payload to update a WorkItem."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    column_id: Optional[uuid.UUID] = None
    description: Optional[str] = None
    priority: Optional[WorkItemPriority] = None
    labels: Optional[List[str]] = None
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    clear_start_date: bool = False
    clear_due_date: bool = False
    is_recurring_daily: Optional[bool] = None
    recurrence_status: Optional[RecurrenceStatus] = None
    assignee_id: Optional[uuid.UUID] = None
    clear_assignee: bool = False


class WorkItemMove(BaseModel):
    """Payload to move a WorkItem to another column and/or position."""

    target_column_id: uuid.UUID
    position: int = Field(default=0, ge=0)


class DailyLogToggleRequest(BaseModel):
    """Payload to mark a Daily Recurring WorkItem completed/uncompleted on a specific date."""

    log_date: date
    is_completed: bool


class WorkItemRead(ORMModel):
    """WorkItem response model including subtasks, daily logs, and comment count."""

    id: uuid.UUID
    project_id: uuid.UUID
    node_id: uuid.UUID
    column_id: uuid.UUID
    title: str
    description: str
    priority: WorkItemPriority
    labels: List[str]
    start_date: Optional[date]
    due_date: Optional[date]
    is_recurring_daily: bool
    recurrence_status: RecurrenceStatus
    recurrence_paused_at: Optional[datetime]
    position: int
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    subtasks: List[SubtaskRead] = Field(default_factory=list)
    daily_logs: List[WorkItemDailyLogRead] = Field(default_factory=list)
    comment_count: int = 0
    node_title: Optional[str] = None
    column_name: Optional[str] = None
    column_role: Optional[str] = None
    assignee_id: Optional[uuid.UUID] = None
    created_by_id: Optional[uuid.UUID] = None
    assignee: Optional[UserSummaryRead] = None
    created_by: Optional[UserSummaryRead] = None


class KanbanColumnCreate(BaseModel):
    """Payload to create a custom middle column between Backlog and Done."""

    name: str = Field(..., min_length=1, max_length=120)
    position: Optional[int] = None


class KanbanColumnUpdate(BaseModel):
    """Payload to rename a Kanban column."""

    name: str = Field(..., min_length=1, max_length=120)


class KanbanColumnsReorder(BaseModel):
    """Payload to reorder custom middle columns."""

    column_ids: List[uuid.UUID]


class KanbanColumnRead(ORMModel):
    """Kanban column response model with nested work items."""

    id: uuid.UUID
    node_id: uuid.UUID
    name: str
    system_role: ColumnRole
    position: int
    work_items: List[WorkItemRead] = Field(default_factory=list)


class NodePlanRead(BaseModel):
    """Complete 1-1 Kanban Plan response for a WhiteboardNode."""

    project: ProjectRead
    node: WhiteboardNodeRead
    all_nodes: List[WhiteboardNodeRead]
    columns: List[KanbanColumnRead]


class PlanCompletionRequest(BaseModel):
    """Request to mark a Node Plan completed or reopened."""

    is_completed: bool
    force: bool = True


class PlanCompletionResult(BaseModel):
    """Result of toggling Node Plan completion."""

    node: WhiteboardNodeRead
    incomplete_task_count: int
