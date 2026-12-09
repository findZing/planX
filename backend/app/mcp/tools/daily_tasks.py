"""MCP tools for Daily Recurring WorkItem controls and per-day completion logs."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_required_date, parse_uuid
from app.schemas.common import RecurrenceStatus
from app.schemas.plan import DailyLogToggleRequest, WorkItemUpdate


def register_daily_task_tools(mcp: FastMCP) -> None:
    """Register Daily Recurring task MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def set_daily_recurrence(
        work_item_id: str,
        is_recurring_daily: bool,
        recurrence_status: RecurrenceStatus = "active",
    ) -> dict[str, Any]:
        """Enable, pause, or resume daily recurrence on a WorkItem.

        Args:
            work_item_id: Target WorkItem UUID.
            is_recurring_daily: Whether daily recurrence is enabled.
            recurrence_status: Desired recurrence state ('active' or 'paused').

        Returns:
            Updated WorkItem object.
        """
        async with planx_service_context("set_daily_recurrence") as service:
            item = await service.update_work_item(
                parse_uuid(work_item_id, "work_item_id"),
                WorkItemUpdate(
                    is_recurring_daily=is_recurring_daily,
                    recurrence_status=recurrence_status,
                ),
            )
            return item.model_dump(mode="json")

    @mcp.tool()
    async def log_daily_task_completion(
        work_item_id: str,
        log_date: str,
        is_completed: bool = True,
    ) -> dict[str, Any]:
        """Log completion for a Daily Recurring WorkItem on a specific YYYY-MM-DD date.

        Args:
            work_item_id: Target recurring WorkItem UUID.
            log_date: ISO YYYY-MM-DD date to log.
            is_completed: Completion flag for that date.

        Returns:
            Updated WorkItem object including refreshed daily_logs.
        """
        async with planx_service_context("log_daily_task_completion") as service:
            item = await service.toggle_daily_log(
                parse_uuid(work_item_id, "work_item_id"),
                DailyLogToggleRequest(
                    log_date=parse_required_date(log_date, "log_date"),
                    is_completed=is_completed,
                ),
            )
            return item.model_dump(mode="json")
