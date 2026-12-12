"""MCP tools for inspecting caller identity, token scopes, and Project member rosters."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.core.auth_context import get_mcp_auth_context
from app.core.exceptions import UnauthorizedError
from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_uuid


def register_identity_tools(mcp: FastMCP) -> None:
    """Register identity and membership inspection MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def whoami() -> dict[str, Any]:
        """Inspect the authenticated user/agent identity, granted MCP scopes, and accessible projects.

        Returns:
            Dictionary describing the acting user/agent, token scopes, project restrictions,
            and summary list of accessible projects with roles.
        """
        actor = get_mcp_auth_context()
        if actor is None:
            raise UnauthorizedError("MCP authentication context is missing.")

        async with planx_service_context("whoami") as service:
            projects = await service.list_projects(include_archived=True)
            return {
                "user_id": str(actor.user_id),
                "username": actor.username,
                "display_name": actor.display_name,
                "actor_type": actor.actor_type,
                "token_id": str(actor.token_id) if actor.token_id else None,
                "token_owner_user_id": (
                    str(actor.token_owner_user_id) if actor.token_owner_user_id else None
                ),
                "scopes": sorted(actor.scopes),
                "allowed_project_ids": (
                    sorted(str(pid) for pid in actor.allowed_project_ids)
                    if actor.allowed_project_ids is not None
                    else None
                ),
                "accessible_projects": [
                    {
                        "id": str(p.id),
                        "name": p.name,
                        "role": p.current_user_role,
                        "status": p.status,
                    }
                    for p in projects
                ],
            }

    @mcp.tool()
    async def list_project_members(project_id: str) -> list[dict[str, Any]]:
        """List all human and AI Agent members of a Project with their roles.

        Args:
            project_id: Target Project UUID.

        Returns:
            List of serialized ProjectMember objects (id, user_id, role, user summary).
        """
        async with planx_service_context("list_project_members") as service:
            members = await service.list_project_members(
                parse_uuid(project_id, "project_id")
            )
            return [m.model_dump(mode="json") for m in members]
