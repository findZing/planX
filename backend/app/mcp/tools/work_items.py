"""MCP tools for WorkItem CRUD, column moves, and Subtask checklist management."""

from __future__ import annotations

from typing import Any, List, Literal, Optional

from mcp.server.fastmcp import FastMCP

from app.core.exceptions import ValidationError
from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_date, parse_uuid
from app.schemas.common import RecurrenceStatus, WorkItemPriority
from app.schemas.plan import (
    SubtaskCreate,
    SubtaskUpdate,
    WorkItemCreate,
    WorkItemMove,
    WorkItemUpdate,
)


def register_work_item_tools(mcp: FastMCP) -> None:
    """Register WorkItem and Subtask MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def create_work_item(
        node_id: str,
        title: str,
        column_id: Optional[str] = None,
        description: str = "",
        priority: WorkItemPriority = "medium",
        labels: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        due_date: Optional[str] = None,
        is_recurring_daily: bool = False,
        subtasks: Optional[List[str]] = None,
        assignee_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create a WorkItem in a Node's Kanban Plan (validates strict Node/Project date bounds).

        Args:
            node_id: Owning WhiteboardNode UUID.
            title: Task title.
            column_id: Optional target KanbanColumn UUID (defaults to Backlog).
            description: Optional Markdown description.
            priority: Priority level ('low', 'medium', 'high', 'urgent').
            labels: Optional list of string labels.
            start_date: Optional YYYY-MM-DD start date.
            due_date: Optional YYYY-MM-DD due date.
            is_recurring_daily: Whether the task repeats daily.
            subtasks: Optional list of initial checklist subtask titles.
            assignee_id: Optional Project member User UUID to assign the task to.

        Returns:
            Created WorkItem object.
        """
        async with planx_service_context("create_work_item") as service:
            item = await service.create_work_item(
                parse_uuid(node_id, "node_id"),
                WorkItemCreate(
                    title=title,
                    column_id=parse_uuid(column_id, "column_id") if column_id else None,
                    description=description,
                    priority=priority,
                    labels=labels or [],
                    start_date=parse_date(start_date, "start_date"),
                    due_date=parse_date(due_date, "due_date"),
                    is_recurring_daily=is_recurring_daily,
                    assignee_id=parse_uuid(assignee_id, "assignee_id") if assignee_id else None,
                    subtasks=subtasks or [],
                ),
            )
            return item.model_dump(mode="json")

    @mcp.tool()
    async def update_work_item(
        work_item_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[WorkItemPriority] = None,
        labels: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        due_date: Optional[str] = None,
        is_recurring_daily: Optional[bool] = None,
        recurrence_status: Optional[RecurrenceStatus] = None,
        assignee_id: Optional[str] = None,
        clear_assignee: bool = False,
    ) -> dict[str, Any]:
        """Update a WorkItem's content, schedule, assignee, or daily recurrence settings.

        Args:
            work_item_id: Target WorkItem UUID.
            title: Optional new title.
            description: Optional new Markdown description.
            priority: Optional new priority.
            labels: Optional replacement label list.
            start_date: Optional YYYY-MM-DD start date.
            due_date: Optional YYYY-MM-DD due date.
            is_recurring_daily: Optional daily recurrence flag.
            recurrence_status: Optional recurrence state ('active' or 'paused').
            assignee_id: Optional Project member User UUID to assign the task to.
            clear_assignee: Set true to unassign the task.

        Returns:
            Updated WorkItem object.
        """
        async with planx_service_context("update_work_item") as service:
            item = await service.update_work_item(
                parse_uuid(work_item_id, "work_item_id"),
                WorkItemUpdate(
                    title=title,
                    description=description,
                    priority=priority,
                    labels=labels,
                    start_date=parse_date(start_date, "start_date"),
                    due_date=parse_date(due_date, "due_date"),
                    is_recurring_daily=is_recurring_daily,
                    recurrence_status=recurrence_status,
                    assignee_id=parse_uuid(assignee_id, "assignee_id") if assignee_id else None,
                    clear_assignee=clear_assignee,
                ),
            )
            return item.model_dump(mode="json")

    @mcp.tool()
    async def move_work_item(
        work_item_id: str,
        target_column_id: str,
        position: int = 0,
    ) -> dict[str, Any]:
        """Move a WorkItem to a different Kanban column and position.

        Args:
            work_item_id: Target WorkItem UUID.
            target_column_id: Destination KanbanColumn UUID.
            position: Zero-based target index within the destination column.

        Returns:
            Updated WorkItem object.
        """
        async with planx_service_context("move_work_item") as service:
            item = await service.move_work_item(
                parse_uuid(work_item_id, "work_item_id"),
                WorkItemMove(
                    target_column_id=parse_uuid(target_column_id, "target_column_id"),
                    position=position,
                ),
            )
            return item.model_dump(mode="json")

    @mcp.tool()
    async def delete_work_item(work_item_id: str) -> dict[str, str]:
        """Delete a WorkItem.

        Args:
            work_item_id: Target WorkItem UUID.

        Returns:
            Confirmation dict with deleted status and work_item_id.
        """
        async with planx_service_context("delete_work_item") as service:
            await service.delete_work_item(parse_uuid(work_item_id, "work_item_id"))
            return {"status": "deleted", "work_item_id": work_item_id}

    @mcp.tool()
    async def manage_subtasks(
        action: Literal["create", "update", "delete"],
        work_item_id: Optional[str] = None,
        subtask_id: Optional[str] = None,
        title: Optional[str] = None,
        is_completed: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Create, update, toggle, or delete checklist subtasks on a WorkItem.

        Args:
            action: Subtask operation ('create', 'update', 'delete').
            work_item_id: Parent WorkItem UUID (required for 'create').
            subtask_id: Target Subtask UUID (required for 'update'/'delete').
            title: Subtask title (required for 'create', optional for 'update').
            is_completed: Optional completion flag.

        Returns:
            Serialized Subtask object or deletion confirmation.

        Raises:
            ValidationError: If required parameters for the requested action are missing.
        """
        async with planx_service_context("manage_subtasks") as service:
            if action == "create" and work_item_id and title:
                st = await service.create_subtask(
                    parse_uuid(work_item_id, "work_item_id"),
                    SubtaskCreate(title=title, is_completed=bool(is_completed)),
                )
                return st.model_dump(mode="json")
            if action == "update" and subtask_id:
                st = await service.update_subtask(
                    parse_uuid(subtask_id, "subtask_id"),
                    SubtaskUpdate(title=title, is_completed=is_completed),
                )
                return st.model_dump(mode="json")
            if action == "delete" and subtask_id:
                await service.delete_subtask(parse_uuid(subtask_id, "subtask_id"))
                return {"status": "deleted", "subtask_id": subtask_id}
            raise ValidationError("Invalid parameters for manage_subtasks.")
