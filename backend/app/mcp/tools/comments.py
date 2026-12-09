"""MCP tools for listing and adding polymorphic Markdown comments."""

from __future__ import annotations

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_date, parse_uuid
from app.schemas.comment import CommentCreate
from app.schemas.common import CommentTargetType


def register_comment_tools(mcp: FastMCP) -> None:
    """Register Comment MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def list_comments(
        project_id: str,
        target_type: CommentTargetType,
        target_id: Optional[str] = None,
        target_date: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """List Markdown comments on a WhiteboardNode, WorkItem, or CalendarDay.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node', 'work_item', 'calendar_day').
            target_id: Target entity UUID (for node or work_item).
            target_date: Target YYYY-MM-DD date (for calendar_day).

        Returns:
            List of serialized Comment objects.
        """
        async with planx_service_context("list_comments") as service:
            comments = await service.list_comments(
                parse_uuid(project_id, "project_id"),
                target_type=target_type,
                target_id=parse_uuid(target_id, "target_id") if target_id else None,
                target_date=parse_date(target_date, "target_date"),
            )
            return [c.model_dump(mode="json") for c in comments]

    @mcp.tool()
    async def add_comment(
        project_id: str,
        target_type: CommentTargetType,
        content: str,
        target_id: Optional[str] = None,
        target_date: Optional[str] = None,
    ) -> dict[str, Any]:
        """Add an AI Agent Markdown comment to a WhiteboardNode, WorkItem, or CalendarDay.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node', 'work_item', 'calendar_day').
            content: Markdown comment body.
            target_id: Target entity UUID (for node or work_item).
            target_date: Target YYYY-MM-DD date (for calendar_day).

        Returns:
            Created Comment object.
        """
        async with planx_service_context("add_comment") as service:
            comment = await service.create_comment(
                parse_uuid(project_id, "project_id"),
                CommentCreate(
                    target_type=target_type,
                    target_id=parse_uuid(target_id, "target_id") if target_id else None,
                    target_date=parse_date(target_date, "target_date"),
                    content=content,
                    author_type="ai_agent",
                ),
            )
            return comment.model_dump(mode="json")
