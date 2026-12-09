"""MCP tools for WhiteboardNode CRUD and DAG auto-layout."""

from __future__ import annotations

from typing import Any, Literal, Optional

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_date, parse_uuid
from app.schemas.common import NodeShape
from app.schemas.whiteboard import WhiteboardNodeCreate, WhiteboardNodeUpdate


def register_whiteboard_node_tools(mcp: FastMCP) -> None:
    """Register WhiteboardNode and auto-layout MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def create_node(
        project_id: str,
        title: str,
        description: str = "",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        shape: NodeShape = "rectangle",
        color: str = "monochrome",
        position_x: Optional[float] = None,
        position_y: Optional[float] = None,
    ) -> dict[str, Any]:
        """Create a WhiteboardNode (stage) with its 1-1 Kanban Plan inside Project date bounds.

        Args:
            project_id: Owning Project UUID.
            title: Stage title.
            description: Markdown description.
            start_date: Optional YYYY-MM-DD start date inside Project window.
            end_date: Optional YYYY-MM-DD end date inside Project window.
            shape: Node shape ('rectangle', 'pill', 'diamond', 'circle').
            color: Accent color key.
            position_x: Optional canvas X coordinate (auto-positioned if omitted).
            position_y: Optional canvas Y coordinate (auto-positioned if omitted).

        Returns:
            Created WhiteboardNode object.
        """
        async with planx_service_context("create_node") as service:
            node = await service.create_node(
                parse_uuid(project_id, "project_id"),
                WhiteboardNodeCreate(
                    title=title,
                    description=description,
                    start_date=parse_date(start_date, "start_date"),
                    end_date=parse_date(end_date, "end_date"),
                    shape=shape,
                    color=color,
                    position_x=position_x,
                    position_y=position_y,
                ),
            )
            return node.model_dump(mode="json")

    @mcp.tool()
    async def update_node(
        node_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        shape: Optional[NodeShape] = None,
        color: Optional[str] = None,
    ) -> dict[str, Any]:
        """Update a WhiteboardNode's metadata, shape, color, or strict stage timeline.

        Args:
            node_id: Target WhiteboardNode UUID.
            title: Optional new stage title.
            description: Optional Markdown description.
            start_date: Optional YYYY-MM-DD start date.
            end_date: Optional YYYY-MM-DD end date.
            shape: Optional node shape.
            color: Optional accent color key.

        Returns:
            Updated WhiteboardNode object.
        """
        async with planx_service_context("update_node") as service:
            node = await service.update_node(
                parse_uuid(node_id, "node_id"),
                WhiteboardNodeUpdate(
                    title=title,
                    description=description,
                    start_date=parse_date(start_date, "start_date"),
                    end_date=parse_date(end_date, "end_date"),
                    shape=shape,
                    color=color,
                ),
            )
            return node.model_dump(mode="json")

    @mcp.tool()
    async def delete_node(node_id: str) -> dict[str, str]:
        """Delete a WhiteboardNode and its 1-1 Kanban Plan.

        Args:
            node_id: Target WhiteboardNode UUID.

        Returns:
            Confirmation dict with deleted status and node_id.
        """
        async with planx_service_context("delete_node") as service:
            await service.delete_node(parse_uuid(node_id, "node_id"))
            return {"status": "deleted", "node_id": node_id}

    @mcp.tool()
    async def auto_layout_whiteboard(
        project_id: str,
        direction: Literal["LR", "TB"] = "LR",
    ) -> list[dict[str, Any]]:
        """Automatically arrange all WhiteboardNodes in a clean DAG layout (LR or TB).

        Args:
            project_id: Target Project UUID.
            direction: Layout direction ('LR' or 'TB').

        Returns:
            List of updated WhiteboardNode objects with arranged coordinates.
        """
        async with planx_service_context("auto_layout_whiteboard") as service:
            nodes = await service.auto_layout_whiteboard(
                parse_uuid(project_id, "project_id"),
                direction=direction,
            )
            return [n.model_dump(mode="json") for n in nodes]
