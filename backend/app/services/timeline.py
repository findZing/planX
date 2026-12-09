"""Strict hierarchical timeline validation for Project -> Node -> WorkItem."""

from __future__ import annotations

from datetime import date
from typing import Iterable, Optional

from app.core.exceptions import TimelineViolationError
from app.models.entities import Project, WhiteboardNode, WorkItem


def resolve_date_update(
    current: Optional[date],
    incoming: Optional[date],
    clear_flag: bool,
) -> Optional[date]:
    """Compute the effective date value from an update payload.

    Args:
        current: Existing date stored on the entity.
        incoming: New date provided in the update payload, if any.
        clear_flag: Explicit flag requesting the date to be cleared to None.

    Returns:
        The resolved date value after applying clear/override semantics.
    """
    if clear_flag:
        return None
    return incoming if incoming is not None else current


def validate_date_order(
    start_date: Optional[date],
    end_date: Optional[date],
    entity_label: str,
) -> None:
    """Ensure start_date is not after end_date when both are provided.

    Args:
        start_date: Optional start date.
        end_date: Optional end or due date.
        entity_label: Human-readable entity name for error context.

    Raises:
        TimelineViolationError: If start_date > end_date.
    """
    if start_date is not None and end_date is not None and start_date > end_date:
        raise TimelineViolationError(
            f"{entity_label} start_date ({start_date.isoformat()}) cannot be after end_date ({end_date.isoformat()}).",
            details={
                "entity": entity_label,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
        )


def validate_node_within_project(
    project: Project,
    node_start: Optional[date],
    node_end: Optional[date],
) -> None:
    """Validate that a WhiteboardNode's dates fit strictly inside its Project timeframe.

    Args:
        project: Owning Project entity.
        node_start: Candidate node start_date.
        node_end: Candidate node end_date.

    Raises:
        TimelineViolationError: If any node date falls outside the Project window.
    """
    validate_date_order(node_start, node_end, "WhiteboardNode")

    for field_name, candidate in (("start_date", node_start), ("end_date", node_end)):
        if candidate is None:
            continue
        if project.start_date is not None and candidate < project.start_date:
            raise TimelineViolationError(
                f"Node {field_name} ({candidate.isoformat()}) is before Project start_date ({project.start_date.isoformat()}).",
                details={
                    "field": field_name,
                    "value": candidate.isoformat(),
                    "project_start_date": project.start_date.isoformat(),
                    "project_end_date": project.end_date.isoformat() if project.end_date else None,
                },
            )
        if project.end_date is not None and candidate > project.end_date:
            raise TimelineViolationError(
                f"Node {field_name} ({candidate.isoformat()}) is after Project end_date ({project.end_date.isoformat()}).",
                details={
                    "field": field_name,
                    "value": candidate.isoformat(),
                    "project_start_date": project.start_date.isoformat() if project.start_date else None,
                    "project_end_date": project.end_date.isoformat(),
                },
            )


def get_effective_work_item_bounds(
    project: Project,
    node: WhiteboardNode,
) -> tuple[Optional[date], Optional[date]]:
    """Compute effective allowed [min_date, max_date] bounds for a WorkItem.

    Args:
        project: Owning Project entity.
        node: Owning WhiteboardNode entity.

    Returns:
        Tuple of (effective_min_date, effective_max_date).
    """
    min_bound = node.start_date if node.start_date is not None else project.start_date
    max_bound = node.end_date if node.end_date is not None else project.end_date
    return min_bound, max_bound


def validate_work_item_within_bounds(
    project: Project,
    node: WhiteboardNode,
    item_start: Optional[date],
    item_due: Optional[date],
) -> None:
    """Validate that a WorkItem's dates stay strictly within Node (or Project) bounds.

    Args:
        project: Owning Project entity.
        node: Owning WhiteboardNode entity.
        item_start: Candidate WorkItem start_date.
        item_due: Candidate WorkItem due_date.

    Raises:
        TimelineViolationError: If any date violates the Node/Project window.
    """
    validate_date_order(item_start, item_due, "WorkItem")
    min_bound, max_bound = get_effective_work_item_bounds(project, node)

    for field_name, candidate in (("start_date", item_start), ("due_date", item_due)):
        if candidate is None:
            continue
        if min_bound is not None and candidate < min_bound:
            raise TimelineViolationError(
                f"WorkItem {field_name} ({candidate.isoformat()}) is before allowed window start ({min_bound.isoformat()}).",
                details={
                    "field": field_name,
                    "value": candidate.isoformat(),
                    "min_date": min_bound.isoformat(),
                    "max_date": max_bound.isoformat() if max_bound else None,
                },
            )
        if max_bound is not None and candidate > max_bound:
            raise TimelineViolationError(
                f"WorkItem {field_name} ({candidate.isoformat()}) is after allowed window end ({max_bound.isoformat()}).",
                details={
                    "field": field_name,
                    "value": candidate.isoformat(),
                    "min_date": min_bound.isoformat() if min_bound else None,
                    "max_date": max_bound.isoformat(),
                },
            )


def validate_project_shrink(
    new_start: Optional[date],
    new_end: Optional[date],
    nodes: Iterable[WhiteboardNode],
    work_items: Iterable[WorkItem],
) -> None:
    """Prevent shrinking a Project's timeframe if child Nodes or WorkItems would fall outside.

    Args:
        new_start: Candidate Project start_date.
        new_end: Candidate Project end_date.
        nodes: Existing WhiteboardNodes belonging to the Project.
        work_items: Existing WorkItems belonging to the Project.

    Raises:
        TimelineViolationError: With detailed conflict list if any child falls outside.
    """
    validate_date_order(new_start, new_end, "Project")
    conflicts: list[dict[str, str]] = []

    for node in nodes:
        for d in (node.start_date, node.end_date):
            if d is None:
                continue
            if (new_start is not None and d < new_start) or (new_end is not None and d > new_end):
                conflicts.append({"type": "node", "id": str(node.id), "title": node.title, "date": d.isoformat()})
                break

    for item in work_items:
        for d in (item.start_date, item.due_date):
            if d is None:
                continue
            if (new_start is not None and d < new_start) or (new_end is not None and d > new_end):
                conflicts.append({"type": "work_item", "id": str(item.id), "title": item.title, "date": d.isoformat()})
                break

    if conflicts:
        raise TimelineViolationError(
            f"Cannot update Project timeframe: {len(conflicts)} child item(s) fall outside the new range.",
            details={"conflicts": conflicts},
        )


def validate_node_shrink(
    project: Project,
    new_start: Optional[date],
    new_end: Optional[date],
    work_items: Iterable[WorkItem],
) -> None:
    """Validate a Node's new timeframe against both parent Project and child WorkItems.

    Args:
        project: Parent Project entity.
        new_start: Candidate Node start_date.
        new_end: Candidate Node end_date.
        work_items: Existing WorkItems inside the Node.

    Raises:
        TimelineViolationError: If outside Project bounds or if any child WorkItem falls outside.
    """
    validate_node_within_project(project, new_start, new_end)

    eff_min = new_start if new_start is not None else project.start_date
    eff_max = new_end if new_end is not None else project.end_date
    conflicts: list[dict[str, str]] = []

    for item in work_items:
        for d in (item.start_date, item.due_date):
            if d is None:
                continue
            if (eff_min is not None and d < eff_min) or (eff_max is not None and d > eff_max):
                conflicts.append({"type": "work_item", "id": str(item.id), "title": item.title, "date": d.isoformat()})
                break

    if conflicts:
        raise TimelineViolationError(
            f"Cannot update Node timeframe: {len(conflicts)} WorkItem(s) fall outside the new range.",
            details={"conflicts": conflicts},
        )
