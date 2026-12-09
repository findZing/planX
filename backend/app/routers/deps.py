"""Shared FastAPI dependencies for REST API v1 routers."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.services.planx_service import PlanXService


def get_service(session: AsyncSession = Depends(get_db_session)) -> PlanXService:
    """Construct a request-scoped PlanXService bound to the current DB session.

    Args:
        session: AsyncSession yielded by get_db_session.

    Returns:
        PlanXService facade for the active request.
    """
    return PlanXService(session)
