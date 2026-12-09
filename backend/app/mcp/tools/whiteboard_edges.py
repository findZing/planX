"""MCP tools for WhiteboardEdge dependency connectors."""

from __future__ import annotations

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_uuid
from app.schemas.common import EdgeLineStyle
from app.schemas.whiteboard import WhiteboardEdgeCreate, WhiteboardEdgeUpdate


def register_whiteboard_edge_tools(mcp: FastMCP) -> None:
    """Register WhiteboardEdge MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def connect_nodes(
        project_id: str,
        source_node_id: str,
        target_node_id: str,
        label: str = "",
        line_style: EdgeLineStyle = "solid",
    ) -> dict[str, Any]:
        """Connect two WhiteboardNodes with a directed dependency edge.

        Args:
            project_id: Owning Project UUID.
            source_node_id: Source WhiteboardNode UUID.
            target_node_id: Target WhiteboardNode UUID.
            label: Optional connector label.
            line_style: Edge line style ('solid' or 'dashed').

        Returns:
            Created WhiteboardEdge object.
        """
        async with planx_service_context("connect_nodes") as service:
            edge = await service.create_edge(
                parse_uuid(project_id, "project_id"),
                WhiteboardEdgeCreate(
                    source_node_id=parse_uuid(source_node_id, "source_node_id"),
                    target_node_id=parse_uuid(target_node_id, "target_node_id"),
                    label=label,
                    line_style=line_style,
                ),
            )
            return edge.model_dump(mode="json")

    @mcp.tool()
    async def update_edge(
        edge_id: str,
        label: Optional[str] = None,
        line_style: Optional[EdgeLineStyle] = None,
    ) -> dict[str, Any]:
        """Update an edge's label or line style.

        Args:
            edge_id: Target WhiteboardEdge UUID.
            label: Optional new label.
            line_style: Optional line style ('solid' or 'dashed').

        Returns:
            Updated WhiteboardEdge object.
        """
        async with planx_service_context("update_edge") as service:
            edge = await service.update_edge(
                parse_uuid(edge_id, "edge_id"),
                WhiteboardEdgeUpdate(label=label, line_style=line_style),
            )
            return edge.model_dump(mode="json")

    @mcp.tool()
    async def delete_edge(edge_id: str) -> dict[str, str]:
        """Delete a directed edge between WhiteboardNodes.

        Args:
            edge_id: Target WhiteboardEdge UUID.

        Returns:
            Confirmation dict with deleted status and edge_id.
        """
        async with planx_service_context("delete_edge") as service:
            await service.delete_edge(parse_uuid(edge_id, "edge_id"))
            return {"status": "deleted", "edge_id": edge_id}
