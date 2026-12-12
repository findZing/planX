"""Request-scoped AuthContext and async-safe ContextVar storage for REST & MCP."""

from __future__ import annotations

import uuid
from contextvars import ContextVar, Token
from dataclasses import dataclass, field
from typing import FrozenSet, Literal, Optional

AuthSource = Literal["web", "mcp"]


@dataclass(frozen=True)
class AuthContext:
    """Immutable authenticated actor descriptor shared across REST API and MCP tools.

    Attributes:
        user_id: Effective acting User UUID (human user or dedicated agent bot user).
        username: Acting user's unique handle.
        display_name: Acting user's display name.
        actor_type: 'human' or 'agent'.
        is_admin: Whether the acting user holds system-level admin privileges.
        source: Origin channel ('web' for REST/SSE or 'mcp' for Streamable HTTP MCP).
        token_owner_user_id: Human user UUID who created the MCP token (equals user_id for PATs).
        token_id: Optional McpToken UUID when authenticated via MCP Bearer token.
        scopes: Granted scope strings (e.g. {'mcp:read', 'mcp:write'}).
        allowed_project_ids: Optional allow-list of Project UUIDs for scoped MCP tokens;
            None means no extra project restriction beyond project_members RBAC.
    """

    user_id: uuid.UUID
    username: str
    display_name: str
    actor_type: str = "human"
    is_admin: bool = False
    source: AuthSource = "web"
    token_owner_user_id: Optional[uuid.UUID] = None
    token_id: Optional[uuid.UUID] = None
    scopes: FrozenSet[str] = field(default_factory=lambda: frozenset({"mcp:read", "mcp:write"}))
    allowed_project_ids: Optional[FrozenSet[uuid.UUID]] = None

    @property
    def is_mcp(self) -> bool:
        """Return True when this request originated from an MCP AI Agent call."""
        return self.source == "mcp"

    @property
    def effective_comment_author_type(self) -> Literal["user", "ai_agent"]:
        """Determine Comment.author_type based on channel and actor identity."""
        if self.source == "mcp" or self.actor_type == "agent":
            return "ai_agent"
        return "user"


_mcp_auth_context: ContextVar[Optional[AuthContext]] = ContextVar(
    "planx_mcp_auth_context",
    default=None,
)


def set_mcp_auth_context(actor: AuthContext) -> Token[Optional[AuthContext]]:
    """Bind an authenticated AuthContext to the current async MCP request task.

    Args:
        actor: Resolved AuthContext from McpAuthMiddleware.

    Returns:
        ContextVar reset token for cleanup in a finally block.
    """
    return _mcp_auth_context.set(actor)


def reset_mcp_auth_context(token: Token[Optional[AuthContext]]) -> None:
    """Reset the MCP AuthContext ContextVar after request completion.

    Args:
        token: Token previously returned by set_mcp_auth_context.
    """
    _mcp_auth_context.reset(token)


def get_mcp_auth_context() -> Optional[AuthContext]:
    """Read the current async request's MCP AuthContext if present.

    Returns:
        Active AuthContext or None if unauthenticated.
    """
    return _mcp_auth_context.get()
