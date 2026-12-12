"""Centralized Project RBAC and MCP Token scope enforcement shared across REST and MCP."""

from __future__ import annotations

import uuid
from typing import Iterable, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.models.entities import ProjectMember
from app.repositories.member_repo import MemberRepository

READ_ROLES = frozenset({"owner", "editor", "agent", "viewer"})
WRITE_ROLES = frozenset({"owner", "editor", "agent"})
OWNER_ROLES = frozenset({"owner"})


class AuthorizationService:
    """Enforces Project membership roles, MCP scopes, and per-token project allow-lists."""

    def __init__(self, session: AsyncSession, actor: Optional[AuthContext]) -> None:
        """Initialize AuthorizationService for a scoped request actor.

        Args:
            session: Active AsyncSession.
            actor: Authenticated AuthContext (or None for legacy unit calls).
        """
        self.session = session
        self.actor = actor
        self.member_repo = MemberRepository(session)

    def require_actor(self) -> AuthContext:
        """Ensure an authenticated AuthContext is present on the current request.

        Returns:
            Active AuthContext.

        Raises:
            UnauthorizedError: When actor is None.
        """
        if self.actor is None:
            raise UnauthorizedError("Authentication required.")
        return self.actor

    def require_scope(self, required_scope: str) -> None:
        """Verify that an MCP token grants the requested scope (no-op for web sessions).

        Args:
            required_scope: Required scope string ('mcp:read' or 'mcp:write').

        Raises:
            ForbiddenError: If an MCP actor lacks the required scope.
        """
        actor = self.require_actor()
        if actor.is_mcp and required_scope not in actor.scopes:
            raise ForbiddenError(
                f"MCP token is missing required scope '{required_scope}'.",
                code="INSUFFICIENT_SCOPE",
            )

    def require_can_create_project(self) -> None:
        """Verify the actor can create a new top-level Project.

        Raises:
            ForbiddenError: If an MCP token lacks 'mcp:write' or is pinned to specific project_ids.
        """
        actor = self.require_actor()
        if actor.is_mcp:
            self.require_scope("mcp:write")
            if actor.allowed_project_ids is not None:
                raise ForbiddenError(
                    "Project-scoped MCP tokens cannot create new top-level projects.",
                    code="PROJECT_SCOPE_RESTRICTED",
                )

    async def require_project_access(
        self,
        project_id: uuid.UUID,
        allowed_roles: Iterable[str],
        required_mcp_scope: str = "mcp:read",
    ) -> ProjectMember:
        """Verify that the acting user belongs to a Project with an allowed role and MCP scope.

        Args:
            project_id: Target Project UUID.
            allowed_roles: Collection of permitted ProjectMember roles.
            required_mcp_scope: Scope required when called via MCP ('mcp:read' or 'mcp:write').

        Returns:
            Verified ProjectMember ORM record.

        Raises:
            UnauthorizedError: If no actor is authenticated.
            ForbiddenError: If scope, project allow-list, or membership role fails.
        """
        actor = self.require_actor()
        if actor.is_mcp:
            self.require_scope(required_mcp_scope)
            if (
                actor.allowed_project_ids is not None
                and project_id not in actor.allowed_project_ids
            ):
                raise ForbiddenError(
                    "This MCP token is not authorized to access the requested project.",
                    code="PROJECT_SCOPE_RESTRICTED",
                )

        membership = await self.member_repo.get_membership(project_id, actor.user_id)
        if membership is None:
            raise ForbiddenError(
                "You do not have access to this project.",
                code="PROJECT_ACCESS_DENIED",
            )
        if membership.role not in set(allowed_roles):
            raise ForbiddenError(
                f"Role '{membership.role}' cannot perform this action on the project.",
                code="INSUFFICIENT_ROLE",
            )
        return membership

    async def require_read(self, project_id: uuid.UUID) -> ProjectMember:
        """Require read access (owner | editor | agent | viewer) and 'mcp:read'."""
        return await self.require_project_access(
            project_id, READ_ROLES, required_mcp_scope="mcp:read"
        )

    async def require_write(self, project_id: uuid.UUID) -> ProjectMember:
        """Require write access (owner | editor | agent) and 'mcp:write'."""
        return await self.require_project_access(
            project_id, WRITE_ROLES, required_mcp_scope="mcp:write"
        )

    async def require_owner(self, project_id: uuid.UUID) -> ProjectMember:
        """Require owner access and 'mcp:write'."""
        return await self.require_project_access(
            project_id, OWNER_ROLES, required_mcp_scope="mcp:write"
        )
