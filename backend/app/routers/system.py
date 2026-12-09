"""System health check and Server-Sent Events (SSE) streaming endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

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
async def stream_events() -> StreamingResponse:
    """Stream Server-Sent Events whenever REST or MCP mutates data.

    Returns:
        Long-lived text/event-stream StreamingResponse.
    """
    return StreamingResponse(
        event_broadcaster.subscribe(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
