"""FastAPI application entrypoint mounting REST API, user-scoped SSE, and authenticated FastMCP."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import PlanXError
from app.db.session import AsyncSessionLocal
from app.mcp.auth_middleware import McpAuthMiddleware
from app.mcp.server import mcp_server
from app.routers.api import api_router
from app.services.auth_service import AuthService

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger("planx")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage upload directory initialization, legacy owner seeding, and FastMCP lifecycle."""
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    try:
        async with AsyncSessionLocal() as session:
            await AuthService(session).ensure_legacy_owner_seeded()
    except Exception:
        logger.exception("Legacy owner bootstrap check failed on startup")

    async with mcp_server.session_manager.run():
        logger.info("planX backend started with authenticated FastMCP mounted at /mcp")
        yield


app = FastAPI(
    title="planX API",
    version="1.1.0",
    description="Minimalist monochrome project planning & execution backend with per-user RBAC and FastMCP.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(PlanXError)
async def planx_error_handler(_request: Request, exc: PlanXError) -> JSONResponse:
    """Translate domain PlanXError exceptions into structured JSON error responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log unexpected server errors without leaking stack traces to clients."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred.",
                "details": {},
            }
        },
    )


app.include_router(api_router)
app.mount("/", McpAuthMiddleware(mcp_server.streamable_http_app()))
