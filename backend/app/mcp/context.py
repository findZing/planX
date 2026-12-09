"""Async session context and contextual error logging for planX MCP tools."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from app.core.exceptions import PlanXError
from app.db.session import AsyncSessionLocal
from app.services.planx_service import PlanXService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def planx_service_context(tool_name: str) -> AsyncIterator[PlanXService]:
    """Yield a scoped PlanXService for an MCP tool call with contextual logging.

    Args:
        tool_name: Registered MCP tool name for structured error logs.

    Yields:
        PlanXService bound to a fresh AsyncSession.
    """
    async with AsyncSessionLocal() as session:
        service = PlanXService(session)
        try:
            yield service
        except PlanXError as exc:
            logger.warning(
                "MCP tool '%s' rejected request [%s]: %s",
                tool_name,
                exc.code,
                exc.message,
            )
            raise
        except Exception:
            logger.exception("Unexpected error while executing MCP tool '%s'", tool_name)
            raise
