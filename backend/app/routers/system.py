"""System health check and user-scoped Server-Sent Events (SSE) streaming endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.db.session import get_db_session
from app.repositories.member_repo import MemberRepository
from app.routers.deps import get_current_actor
from app.services.events import event_broadcaster

router = APIRouter()


@router.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """Return service health status for Docker and monitoring checks.

    Returns:
        Dictionary indicating service health and name.
    """
    return {"status": "ok", "service": "planx-backend"}


@router.get("/events/stream", tags=["events"])
async def stream_events(
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    """Stream Server-Sent Events strictly scoped to Projects accessible by the authenticated user.

    Args:
        actor: Authenticated AuthContext resolved from cookie or Bearer JWT.
        session: Request-scoped AsyncSession used to fetch initial project memberships.

    Returns:
        Long-lived text/event-stream StreamingResponse.
    """
    project_ids = await MemberRepository(session).list_user_project_ids(actor.user_id)
    initial_ids = [str(pid) for pid in project_ids]
    return StreamingResponse(
        event_broadcaster.subscribe(actor.user_id, initial_ids),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
