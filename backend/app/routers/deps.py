"""Shared FastAPI dependencies for authentication, CSRF protection, cookies, and services."""

from __future__ import annotations

from typing import Optional
from urllib.parse import urlparse

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db_session
from app.repositories.user_repo import UserRepository
from app.services.planx_service import PlanXService

ACCESS_COOKIE_NAME = "planx_access_token"
REFRESH_COOKIE_NAME = "planx_refresh_token"
OAUTH_STATE_COOKIE_NAME = "planx_oauth_state"

_MUTATION_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
) -> None:
    """Attach HttpOnly access and refresh session cookies to an HTTP response.

    Args:
        response: FastAPI Response or RedirectResponse.
        access_token: Signed JWT access token.
        refresh_token: Raw opaque refresh token.
    """
    settings = get_settings()
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.auth_access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.auth_refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear HttpOnly authentication cookies on logout.

    Args:
        response: FastAPI Response.
    """
    settings = get_settings()
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        secure=settings.auth_cookie_secure,
        samesite="lax",
    )
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        secure=settings.auth_cookie_secure,
        samesite="lax",
    )


def _extract_origin(request: Request) -> Optional[str]:
    """Extract normalized scheme://host[:port] from Origin or Referer header."""
    origin = request.headers.get("origin")
    if origin:
        return origin.rstrip("/")
    referer = request.headers.get("referer")
    if referer:
        parsed = urlparse(referer)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}"
    return None


def _enforce_csrf_for_cookie_request(request: Request) -> None:
    """Reject cross-site cookie-authenticated mutations when Origin/Referer mismatches CORS_ORIGINS."""
    if request.method.upper() not in _MUTATION_METHODS:
        return
    origin = _extract_origin(request)
    if not origin:
        return
    settings = get_settings()
    allowed = {o.rstrip("/") for o in settings.cors_origin_list}
    allowed.add(settings.normalized_frontend_url)
    if origin not in allowed:
        raise ForbiddenError(
            "Cross-site request blocked by CSRF origin verification.",
            code="CSRF_ORIGIN_MISMATCH",
        )


def _extract_bearer_token(request: Request) -> Optional[str]:
    """Extract a Bearer JWT from the Authorization header if present."""
    header = request.headers.get("authorization")
    if not header:
        return None
    parts = header.strip().split(None, 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


async def _resolve_actor_from_token(
    token: str,
    session: AsyncSession,
) -> AuthContext:
    """Decode JWT access token and load an active User into AuthContext."""
    user_id = decode_access_token(token)
    user = await UserRepository(session).get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account not found or inactive.", code="ACCOUNT_INACTIVE")
    return AuthContext(
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        actor_type=user.actor_type,
        is_admin=user.is_admin,
        source="web",
    )


async def get_current_actor(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> AuthContext:
    """Authenticate a REST or SSE request via Bearer JWT or HttpOnly access cookie.

    Args:
        request: Incoming FastAPI Request.
        session: Request-scoped AsyncSession.

    Returns:
        Authenticated AuthContext.

    Raises:
        UnauthorizedError: When credentials are missing, expired, or invalid.
        ForbiddenError: When cookie-authenticated mutation fails CSRF origin check.
    """
    bearer = _extract_bearer_token(request)
    if bearer:
        return await _resolve_actor_from_token(bearer, session)

    cookie_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if cookie_token:
        _enforce_csrf_for_cookie_request(request)
        return await _resolve_actor_from_token(cookie_token, session)

    raise UnauthorizedError("Authentication required.", code="AUTH_REQUIRED")


async def get_optional_actor(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> Optional[AuthContext]:
    """Resolve AuthContext when valid credentials are present, else return None."""
    try:
        return await get_current_actor(request, session)
    except UnauthorizedError:
        return None


def get_service(
    session: AsyncSession = Depends(get_db_session),
    actor: AuthContext = Depends(get_current_actor),
) -> PlanXService:
    """Construct a request-scoped, user-authorized PlanXService facade.

    Args:
        session: AsyncSession yielded by get_db_session.
        actor: Authenticated AuthContext resolved by get_current_actor.

    Returns:
        PlanXService facade bound to the active request and user.
    """
    return PlanXService(session, actor=actor)
