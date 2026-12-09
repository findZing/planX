"""REST API v1 endpoints for Project Calendar views."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends

from app.routers.deps import get_service
from app.schemas.calendar import CalendarRead
from app.services.planx_service import PlanXService

router = APIRouter(tags=["calendar"])


@router.get("/projects/{project_id}/calendar", response_model=CalendarRead)
async def get_calendar(
    project_id: uuid.UUID,
    start_date: date,
    end_date: date,
    service: PlanXService = Depends(get_service),
) -> CalendarRead:
    """Fetch Month/Day Calendar data including Daily Recurring projections and day comment counts.

    Args:
        project_id: Target Project UUID.
        start_date: Inclusive calendar range start date.
        end_date: Inclusive calendar range end date.
        service: Request-scoped PlanXService dependency.

    Returns:
        CalendarRead payload.
    """
    return await service.get_calendar(project_id, start_date, end_date)
