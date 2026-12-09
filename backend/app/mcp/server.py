"""FastMCP Streamable HTTP server entrypoint registering all planX tool modules."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.mcp.tools.calendar import register_calendar_tools
from app.mcp.tools.comments import register_comment_tools
from app.mcp.tools.daily_tasks import register_daily_task_tools
from app.mcp.tools.plan_columns import register_plan_column_tools
from app.mcp.tools.projects import register_project_tools
from app.mcp.tools.whiteboard_edges import register_whiteboard_edge_tools
from app.mcp.tools.whiteboard_nodes import register_whiteboard_node_tools
from app.mcp.tools.whiteboard_notes import register_whiteboard_note_tools
from app.mcp.tools.work_items import register_work_item_tools

mcp_server = FastMCP(
    name="planX",
    stateless_http=True,
    json_response=True,
)

register_project_tools(mcp_server)
register_whiteboard_node_tools(mcp_server)
register_whiteboard_edge_tools(mcp_server)
register_whiteboard_note_tools(mcp_server)
register_plan_column_tools(mcp_server)
register_work_item_tools(mcp_server)
register_daily_task_tools(mcp_server)
register_calendar_tools(mcp_server)
register_comment_tools(mcp_server)
