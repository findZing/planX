"""Pure ASGI authentication middleware for FastMCP Streamable HTTP endpoints."""

from __future__ import annotations

import json
import logging
from typing import Optional

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.auth_context import reset_mcp_auth_context, set_mcp_auth_context
from app.core.exceptions import UnauthorizedError
from app.db.session import AsyncSessionLocal
from app.services.mcp_token_service import McpTokenService

logger = logging.getLogger(__name__)


def _extract_token_from_scope(scope: Scope) -> Optional[str]:
    """Extract an MCP bearer token from ASGI HTTP headers (Authorization or X-API-Key).

    Args:
        scope: ASGI HTTP scope dictionary.

    Returns:
        Raw token string if present, otherwise None.
    """
    raw_headers = scope.get("headers") or []
    auth_value: Optional[str] = None
    api_key_value: Optional[str] = None
    for key_bytes, val_bytes in raw_headers:
        key = key_bytes.decode("latin-1").lower()
        if key == "authorization":
            auth_value = val_bytes.decode("latin-1").strip()
        elif key == "x-api-key":
            api_key_value = val_bytes.decode("latin-1").strip()

    if auth_value:
        parts = auth_value.split(None, 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
    if api_key_value:
        return api_key_value
    return None


async def _send_unauthorized(send: Send, code: str, message: str) -> None:
    """Emit a structured 401 JSON response directly over ASGI send."""
    body = json.dumps(
        {
            "error": {
                "code": code,
                "message": message,
                "details": {},
            }
        }
    ).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"www-authenticate", b'Bearer realm="planX MCP"'),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


class McpAuthMiddleware:
    """Pure ASGI middleware enforcing User/Agent MCP Bearer Token authentication.

    Implemented as pure ASGI (rather than Starlette BaseHTTPMiddleware) so Streamable HTTP
    chunked/SSE responses remain intact without ClosedResourceError issues.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Wrap an ASGI MCP sub-application with token authentication.

        Args:
            app: Underlying FastMCP Streamable HTTP ASGI app.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Validate bearer token on HTTP requests and populate AuthContext ContextVar."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if scope.get("method", "").upper() == "OPTIONS":
            await self.app(scope, receive, send)
            return

        raw_token = _extract_token_from_scope(scope)
        if not raw_token:
            await _send_unauthorized(
                send,
                code="MCP_AUTH_REQUIRED",
                message="Missing Authorization: Bearer <planx-mcp-token> header.",
            )
            return

        try:
            async with AsyncSessionLocal() as session:
                token_service = McpTokenService(session)
                actor = await token_service.resolve_bearer_token(raw_token)
        except UnauthorizedError as exc:
            logger.warning("Rejected MCP request [%s]: %s", exc.code, exc.message)
            await _send_unauthorized(send, code=exc.code, message=exc.message)
            return
        except Exception:
            logger.exception("Unexpected error during MCP token verification")
            await _send_unauthorized(
                send,
                code="MCP_AUTH_ERROR",
                message="Authentication verification failed.",
            )
            return

        reset_token = set_mcp_auth_context(actor)
        try:
            await self.app(scope, receive, send)
        finally:
            reset_mcp_auth_context(reset_token)
