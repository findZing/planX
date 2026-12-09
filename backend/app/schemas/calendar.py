"""Pydantic schemas for Calendar views and daily recurring occurrences."""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from pydantic import BaseModel

from app.schemas.plan import WorkItemRead
from app.schemas.project import ProjectRead
from app.schemas.whiteboard import WhiteboardNodeRead


class CalendarOccurrence(BaseModel):
    """Expanded calendar entry (either regular WorkItem or a Daily Recurring date instance)."""

    work_item: WorkItemRead
    occurrence_date: Optional[date] = None
    is_daily_instance: bool = False
    is_completed_for_date: bool = False


class CalendarDayCommentSummary(BaseModel):
    """Count of day comments per calendar date for Month Grid indicators."""

    target_date: date
    count: int


class CalendarRead(BaseModel):
    """Calendar data for a requested date range within a Project."""

    project: ProjectRead
    nodes: List[WhiteboardNodeRead]
    scheduled_items: List[WorkItemRead]
    daily_occurrences: List[CalendarOccurrence]
    unscheduled_items: List[WorkItemRead]
    recurring_items: List[WorkItemRead]
    day_comment_counts: List[CalendarDayCommentSummary]
