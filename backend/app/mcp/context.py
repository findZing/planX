"""Async session context, AuthContext injection, and structured logging for planX MCP tools."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app.core.auth_context import get_mcp_auth_context
from app.core.exceptions import PlanXError, UnauthorizedError
from app.db.session import AsyncSessionLocal
from app.services.planx_service import PlanXService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def planx_service_context(tool_name: str) -> AsyncIterator[PlanXService]:
    """Yield a user-scoped PlanXService for an MCP tool call with contextual logging.

    Args:
        tool_name: Registered MCP tool name for structured error logs.

    Yields:
        PlanXService bound to a fresh AsyncSession and the authenticated MCP AuthContext.

    Raises:
        UnauthorizedError: If called without an authenticated MCP AuthContext.
    """
    actor = get_mcp_auth_context()
    if actor is None:
        raise UnauthorizedError(
            "MCP authentication context is missing.",
            code="MCP_AUTH_REQUIRED",
        )

    async with AsyncSessionLocal() as session:
        service = PlanXService(session, actor=actor)
        try:
            yield service
        except PlanXError as exc:
            logger.warning(
                "MCP tool '%s' rejected request for actor '%s' [%s]: %s",
                tool_name,
                actor.username,
                exc.code,
                exc.message,
            )
            raise
        except Exception:
            logger.exception(
                "Unexpected error while executing MCP tool '%s' for actor '%s'",
                tool_name,
                actor.username,
            )
            raise
