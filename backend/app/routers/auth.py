"""REST API v1 endpoints for Auth, Google/Gmail OAuth 2.0, Profile, Users search, and Agent Bots."""

from __future__ import annotations

import logging
import uuid
from typing import List, Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import PlanXError
from app.db.session import get_db_session
from app.routers.deps import (
    OAUTH_STATE_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    clear_auth_cookies,
    get_current_actor,
    get_optional_actor,
    set_auth_cookies,
)
from app.schemas.auth import (
    AgentBotCreate,
    AgentBotRead,
    AgentBotUpdate,
    AuthSessionResponse,
    AuthStatusRead,
    AuthUserRead,
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    SetPasswordRequest,
    UserProfileUpdate,
    UserSummaryRead,
)
from app.services.auth_service import AuthService
from app.services.google_oauth_service import GoogleOAuthService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["auth"])


@router.get("/auth/status", response_model=AuthStatusRead)
async def get_auth_status(
    session: AsyncSession = Depends(get_db_session),
) -> AuthStatusRead:
    """Return public authentication capabilities (signup enabled, Google OAuth enabled).

    Args:
        session: Async DB session.

    Returns:
        AuthStatusRead DTO.
    """
    return await AuthService(session).get_auth_status()


@router.post(
    "/auth/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> AuthSessionResponse:
    """Register a new human user account and set HttpOnly session cookies.

    Args:
        payload: Username, display_name, optional email, and password.
        request: Incoming request for User-Agent metadata.
        response: Outgoing response for setting auth cookies.
        session: Async DB session.

    Returns:
        AuthSessionResponse with user profile and access token.
    """
    user, access_token, raw_refresh = await AuthService(session).register(
        payload, user_agent=request.headers.get("user-agent")
    )
    set_auth_cookies(response, access_token, raw_refresh)
    return AuthSessionResponse(user=user, access_token=access_token)


@router.post("/auth/login", response_model=AuthSessionResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> AuthSessionResponse:
    """Authenticate a human user with username/email and password.

    Args:
        payload: Login credentials.
        request: Incoming request.
        response: Outgoing response for setting auth cookies.
        session: Async DB session.

    Returns:
        AuthSessionResponse with user profile and access token.
    """
    user, access_token, raw_refresh = await AuthService(session).login(
        payload, user_agent=request.headers.get("user-agent")
    )
    set_auth_cookies(response, access_token, raw_refresh)
    return AuthSessionResponse(user=user, access_token=access_token)


@router.post("/auth/refresh", response_model=AuthSessionResponse)
async def refresh_session(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> AuthSessionResponse:
    """Rotate the HttpOnly refresh token cookie and mint a new access token.

    Args:
        request: Incoming request containing planx_refresh_token cookie.
        response: Outgoing response for updating rotated cookies.
        session: Async DB session.

    Returns:
        AuthSessionResponse with refreshed access token.
    """
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    user, access_token, new_refresh = await AuthService(session).refresh_session(
        raw_refresh, user_agent=request.headers.get("user-agent")
    )
    set_auth_cookies(response, access_token, new_refresh)
    return AuthSessionResponse(user=user, access_token=access_token)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Revoke the current refresh session and clear authentication cookies.

    Args:
        request: Incoming request.
        response: Outgoing response.
        session: Async DB session.
    """
    await AuthService(session).logout(request.cookies.get(REFRESH_COOKIE_NAME))
    clear_auth_cookies(response)


@router.get("/auth/me", response_model=AuthUserRead)
async def get_me(
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AuthUserRead:
    """Return the currently authenticated user's profile and linked OAuth providers.

    Args:
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        AuthUserRead DTO.
    """
    return await AuthService(session).get_me(actor.user_id)


@router.patch("/auth/me", response_model=AuthUserRead)
async def update_me(
    payload: UserProfileUpdate,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AuthUserRead:
    """Update the authenticated user's display name, email, or avatar URL.

    Args:
        payload: Partial profile update body.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Updated AuthUserRead DTO.
    """
    return await AuthService(session).update_profile(actor.user_id, payload)


@router.post("/auth/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChangeRequest,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Rotate password for a user who already has a local password.

    Args:
        payload: Current and new passwords.
        actor: Authenticated AuthContext.
        session: Async DB session.
    """
    await AuthService(session).change_password(actor.user_id, payload)


@router.post("/auth/set-password", response_model=AuthUserRead)
async def set_password(
    payload: SetPasswordRequest,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AuthUserRead:
    """Establish a local fallback password for Google-only accounts.

    Args:
        payload: New password body.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Updated AuthUserRead DTO.
    """
    return await AuthService(session).set_password(actor.user_id, payload)


# Google / Gmail OAuth 2.0 (OIDC + PKCE)
@router.get("/auth/google/login")
async def google_login(
    next: Optional[str] = Query(default="/"),
    mode: str = Query(default="login", pattern="^(login|link)$"),
    actor: Optional[AuthContext] = Depends(get_optional_actor),
    session: AsyncSession = Depends(get_db_session),
) -> RedirectResponse:
    """Start Google/Gmail OAuth 2.0 PKCE flow and redirect the browser to Google consent.

    Args:
        next: Safe relative frontend path to return to after completion.
        mode: 'login' to sign in/sign up or 'link' to connect Google in Settings.
        actor: Optional current AuthContext (required when mode == 'link').
        session: Async DB session.

    Returns:
        302 RedirectResponse to Google OAuth consent screen with HttpOnly state cookie.
    """
    oauth_service = GoogleOAuthService(session)
    redirect_url, state_cookie = oauth_service.build_authorization_redirect(
        next_path=next,
        mode=mode,
        link_user_id=actor.user_id if actor else None,
    )
    settings = get_settings()
    redirect = RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)
    redirect.set_cookie(
        key=OAUTH_STATE_COOKIE_NAME,
        value=state_cookie,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        max_age=settings.auth_oauth_state_ttl_seconds,
        path="/api/v1/auth/google",
    )
    return redirect


@router.get("/auth/google/callback")
async def google_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    session: AsyncSession = Depends(get_db_session),
) -> RedirectResponse:
    """Handle Google OAuth callback, verify OIDC id_token, set session cookies, and redirect to UI.

    Args:
        request: Incoming request containing state cookie and headers.
        code: Authorization code from Google.
        state: CSRF state token from Google.
        error: Optional OAuth error code returned by Google.
        session: Async DB session.

    Returns:
        302 RedirectResponse back to frontend destination (or /login with error query).
    """
    settings = get_settings()
    frontend_base = settings.normalized_frontend_url

    def _error_redirect(err_code: str, target_path: str = "/login") -> RedirectResponse:
        qs = urlencode({"oauth_error": err_code})
        resp = RedirectResponse(
            url=f"{frontend_base}{target_path}?{qs}",
            status_code=status.HTTP_302_FOUND,
        )
        resp.delete_cookie(key=OAUTH_STATE_COOKIE_NAME, path="/api/v1/auth/google")
        return resp

    if error:
        return _error_redirect(error)
    if not code or not state:
        return _error_redirect("missing_code_or_state")

    try:
        _user, access_token, raw_refresh, safe_next = await GoogleOAuthService(
            session
        ).handle_callback(
            code=code,
            state=state,
            state_cookie=request.cookies.get(OAUTH_STATE_COOKIE_NAME),
            user_agent=request.headers.get("user-agent"),
        )
    except PlanXError as exc:
        logger.warning("Google OAuth callback rejected [%s]: %s", exc.code, exc.message)
        return _error_redirect(exc.code.lower())
    except Exception:
        logger.exception("Unexpected error during Google OAuth callback")
        return _error_redirect("oauth_failed")

    redirect = RedirectResponse(
        url=f"{frontend_base}{safe_next}",
        status_code=status.HTTP_302_FOUND,
    )
    redirect.delete_cookie(key=OAUTH_STATE_COOKIE_NAME, path="/api/v1/auth/google")
    set_auth_cookies(redirect, access_token, raw_refresh)
    return redirect


@router.delete("/auth/oauth/google", response_model=AuthUserRead)
async def unlink_google(
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AuthUserRead:
    """Unlink a connected Google/Gmail identity from the current user's account.

    Args:
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Updated AuthUserRead DTO.
    """
    return await GoogleOAuthService(session).unlink_google_account(actor.user_id)


# User Directory Search
@router.get("/users/search", response_model=List[UserSummaryRead])
async def search_users(
    q: str = Query(default="", max_length=120),
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> List[UserSummaryRead]:
    """Search active users and the current user's AI Agent Bots for adding project members.

    Args:
        q: Search query matching username, display_name, or email.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Matching UserSummaryRead list.
    """
    return await AuthService(session).search_users(actor, q)


# Dedicated AI Agent Bot Accounts
@router.get("/agents", response_model=List[AgentBotRead])
async def list_agent_bots(
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> List[AgentBotRead]:
    """List AI Agent Bot accounts owned by the authenticated human user.

    Args:
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        List of owned AgentBotRead DTOs.
    """
    return await AuthService(session).list_agent_bots(actor.user_id)


@router.post(
    "/agents",
    response_model=AgentBotRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_agent_bot(
    payload: AgentBotCreate,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AgentBotRead:
    """Create a dedicated AI Agent Bot identity (`actor_type='agent'`).

    Args:
        payload: Bot username, display_name, and optional avatar_url.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Created AgentBotRead DTO.
    """
    return await AuthService(session).create_agent_bot(actor.user_id, payload)


@router.patch("/agents/{bot_id}", response_model=AgentBotRead)
async def update_agent_bot(
    bot_id: uuid.UUID,
    payload: AgentBotUpdate,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> AgentBotRead:
    """Update an owned AI Agent Bot's display name, avatar, or active flag.

    Args:
        bot_id: Target Agent Bot UUID.
        payload: Partial update payload.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Updated AgentBotRead DTO.
    """
    return await AuthService(session).update_agent_bot(actor.user_id, bot_id, payload)


@router.delete("/agents/{bot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent_bot(
    bot_id: uuid.UUID,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Permanently delete an owned AI Agent Bot along with its tokens and memberships.

    Args:
        bot_id: Target Agent Bot UUID.
        actor: Authenticated AuthContext.
        session: Async DB session.
    """
    await AuthService(session).delete_agent_bot(actor.user_id, bot_id)
