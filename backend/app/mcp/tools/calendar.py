"""MCP tool for querying Project Calendar items and daily projections."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_required_date, parse_uuid


def register_calendar_tools(mcp: FastMCP) -> None:
    """Register Calendar MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def list_calendar_items(
        project_id: str,
        start_date: str,
        end_date: str,
    ) -> dict[str, Any]:
        """Query Project timeline, Node stages, scheduled tasks, daily occurrences, and unscheduled tasks.

        Args:
            project_id: Target Project UUID.
            start_date: Inclusive range start date (YYYY-MM-DD).
            end_date: Inclusive range end date (YYYY-MM-DD).

        Returns:
            Serialized CalendarRead structure.
        """
        async with planx_service_context("list_calendar_items") as service:
            cal = await service.get_calendar(
                parse_uuid(project_id, "project_id"),
                parse_required_date(start_date, "start_date"),
                parse_required_date(end_date, "end_date"),
            )
            return cal.model_dump(mode="json")
