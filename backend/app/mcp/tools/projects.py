"""MCP tools for Project listing, roadmap inspection, creation, and updates."""

from __future__ import annotations

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_date, parse_uuid
from app.schemas.common import ProjectStatus
from app.schemas.project import ProjectCreate, ProjectUpdate


def register_project_tools(mcp: FastMCP) -> None:
    """Register Project-related MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def list_projects(include_archived: bool = False) -> list[dict[str, Any]]:
        """List all planX projects with timeline bounds, node progress, and task stats.

        Args:
            include_archived: Whether to include archived projects.

        Returns:
            List of serialized Project summaries.
        """
        async with planx_service_context("list_projects") as service:
            projects = await service.list_projects(include_archived=include_archived)
            return [p.model_dump(mode="json") for p in projects]

    @mcp.tool()
    async def get_project_roadmap(project_id: str) -> dict[str, Any]:
        """Fetch the complete roadmap context of a Project (dates, Nodes, Edges, Notes, progress).

        Args:
            project_id: Project UUID string.

        Returns:
            Full WhiteboardRead structure serialized as JSON dict.
        """
        async with planx_service_context("get_project_roadmap") as service:
            wb = await service.get_whiteboard(parse_uuid(project_id, "project_id"))
            return wb.model_dump(mode="json")

    @mcp.tool()
    async def create_project(
        name: str,
        description: str = "",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create a new Project with optional overall Markdown description and timeline bounds.

        Args:
            name: Project name.
            description: Optional Markdown description.
            start_date: Optional YYYY-MM-DD project start date.
            end_date: Optional YYYY-MM-DD project end date.

        Returns:
            Created Project object.
        """
        async with planx_service_context("create_project") as service:
            project = await service.create_project(
                ProjectCreate(
                    name=name,
                    description=description,
                    start_date=parse_date(start_date, "start_date"),
                    end_date=parse_date(end_date, "end_date"),
                )
            )
            return project.model_dump(mode="json")

    @mcp.tool()
    async def update_project(
        project_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[ProjectStatus] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        is_starred: Optional[bool] = None,
        is_archived: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Update a Project (including marking completed to stop daily tasks, or archiving).

        Note: Hard deletion of Projects is intentionally not exposed over MCP for safety.

        Args:
            project_id: Target Project UUID.
            name: Optional new name.
            description: Optional Markdown description.
            status: 'active' or 'completed' (stops daily recurring tasks when completed).
            start_date: Optional YYYY-MM-DD start date (validated against child Nodes/Tasks).
            end_date: Optional YYYY-MM-DD end date (validated against child Nodes/Tasks).
            is_starred: Optional star toggle.
            is_archived: Optional archive toggle.

        Returns:
            Updated Project object.
        """
        async with planx_service_context("update_project") as service:
            project = await service.update_project(
                parse_uuid(project_id, "project_id"),
                ProjectUpdate(
                    name=name,
                    description=description,
                    status=status,
                    start_date=parse_date(start_date, "start_date"),
                    end_date=parse_date(end_date, "end_date"),
                    is_starred=is_starred,
                    is_archived=is_archived,
                ),
            )
            return project.model_dump(mode="json")
