"""Daily recurring task projection engine with Project-completion and Pause stop rules."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Optional

from app.models.entities import Project, WhiteboardNode, WorkItem


def compute_daily_occurrence_dates(
    project: Project,
    node: Optional[WhiteboardNode],
    item: WorkItem,
    range_start: date,
    range_end: date,
) -> List[date]:
    """Compute all dates within [range_start, range_end] where a Daily Recurring WorkItem appears.

    Stop Rules:
        - When ``project.status == 'completed'``, recurrence stops after ``project.completed_at`` date.
        - When ``item.recurrence_status == 'paused'``, recurrence stops after ``item.recurrence_paused_at`` date.
        - Historical completed logs in ``item.daily_logs`` within the range are ALWAYS preserved.

    Args:
        project: Owning Project entity.
        node: Owning WhiteboardNode entity (optional).
        item: Daily recurring WorkItem with preloaded ``daily_logs``.
        range_start: Inclusive start date of the Calendar view window.
        range_end: Inclusive end date of the Calendar view window.

    Returns:
        Sorted list of distinct dates where this daily item should be displayed.
    """
    if not item.is_recurring_daily:
        return []

    logged_dates = {
        log.log_date
        for log in item.daily_logs
        if range_start <= log.log_date <= range_end
    }

    # Determine recurrence start date
    item_start = (
        item.start_date
        or (node.start_date if node and node.start_date else None)
        or project.start_date
        or item.created_at.date()
    )

    # Determine upper bound from schedule + stop rules
    upper_candidates: List[date] = [range_end]
    if item.due_date is not None:
        upper_candidates.append(item.due_date)
    if node is not None and node.end_date is not None:
        upper_candidates.append(node.end_date)
    if project.end_date is not None:
        upper_candidates.append(project.end_date)

    # Stop Rule 1: Project completed -> no future occurrences after completion date
    if project.status == "completed":
        cutoff = project.completed_at.date() if project.completed_at else date.today()
        upper_candidates.append(cutoff)

    # Stop Rule 2: Task paused -> no future occurrences after pause date
    if item.recurrence_status == "paused":
        cutoff = item.recurrence_paused_at.date() if item.recurrence_paused_at else date.today()
        upper_candidates.append(cutoff)

    effective_start = max(range_start, item_start)
    effective_end = min(upper_candidates)

    result_dates = set(logged_dates)
    if effective_start <= effective_end:
        current = effective_start
        while current <= effective_end:
            result_dates.add(current)
            current += timedelta(days=1)

    return sorted(result_dates)


def build_daily_log_lookup(item: WorkItem) -> Dict[date, bool]:
    """Map log_date -> is_completed for fast lookup during Calendar expansion.

    Args:
        item: WorkItem with preloaded daily_logs.

    Returns:
        Dictionary mapping each logged date to its completion boolean.
    """
    return {log.log_date: log.is_completed for log in item.daily_logs}
