"""REST API v1 router aggregator composing all domain sub-routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.routers.auth import router as auth_router
from app.routers.calendar import router as calendar_router
from app.routers.comments import router as comments_router
from app.routers.mcp_tokens import router as mcp_tokens_router
from app.routers.media import router as media_router
from app.routers.members import router as members_router
from app.routers.plan import router as plan_router
from app.routers.projects import router as projects_router
from app.routers.system import router as system_router
from app.routers.whiteboard import router as whiteboard_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(system_router)
api_router.include_router(auth_router)
api_router.include_router(members_router)
api_router.include_router(mcp_tokens_router)
api_router.include_router(projects_router)
api_router.include_router(whiteboard_router)
api_router.include_router(plan_router)
api_router.include_router(calendar_router)
api_router.include_router(comments_router)
api_router.include_router(media_router)
