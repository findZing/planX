"""MCP tools for WhiteboardNote sticky notes."""

from __future__ import annotations

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_uuid
from app.schemas.whiteboard import WhiteboardNoteCreate, WhiteboardNoteUpdate


def register_whiteboard_note_tools(mcp: FastMCP) -> None:
    """Register WhiteboardNote MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def create_note(
        project_id: str,
        content: str,
        color: str = "warm_yellow",
        position_x: float = 120.0,
        position_y: float = 340.0,
    ) -> dict[str, Any]:
        """Create a Markdown + Image sticky note on a Project's Whiteboard.

        Args:
            project_id: Owning Project UUID.
            content: Markdown note content.
            color: Sticky note color key.
            position_x: Canvas X coordinate.
            position_y: Canvas Y coordinate.

        Returns:
            Created WhiteboardNote object.
        """
        async with planx_service_context("create_note") as service:
            note = await service.create_note(
                parse_uuid(project_id, "project_id"),
                WhiteboardNoteCreate(
                    content=content,
                    color=color,
                    position_x=position_x,
                    position_y=position_y,
                ),
            )
            return note.model_dump(mode="json")

    @mcp.tool()
    async def update_note(
        note_id: str,
        content: Optional[str] = None,
        color: Optional[str] = None,
    ) -> dict[str, Any]:
        """Update a Whiteboard sticky note's Markdown content or color.

        Args:
            note_id: Target WhiteboardNote UUID.
            content: Optional new Markdown content.
            color: Optional new color key.

        Returns:
            Updated WhiteboardNote object.
        """
        async with planx_service_context("update_note") as service:
            note = await service.update_note(
                parse_uuid(note_id, "note_id"),
                WhiteboardNoteUpdate(content=content, color=color),
            )
            return note.model_dump(mode="json")

    @mcp.tool()
    async def delete_note(note_id: str) -> dict[str, str]:
        """Delete a Whiteboard sticky note.

        Args:
            note_id: Target WhiteboardNote UUID.

        Returns:
            Confirmation dict with deleted status and note_id.
        """
        async with planx_service_context("delete_note") as service:
            await service.delete_note(parse_uuid(note_id, "note_id"))
            return {"status": "deleted", "note_id": note_id}
