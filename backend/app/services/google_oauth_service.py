"""Google / Gmail OAuth 2.0 (OpenID Connect + PKCE) authentication and account linking service."""

from __future__ import annotations

import asyncio
import logging
import secrets
import uuid
from dataclasses import dataclass
from typing import Any, Optional, Tuple
from urllib.parse import urlencode

import httpx
import jwt
from jwt import PyJWKClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    PlanXError,
    UnauthorizedError,
    ValidationError,
)
from app.core.security import (
    create_signed_state_token,
    decode_signed_state_token,
    generate_pkce_pair,
)
from app.models.entities import User, UserOAuthAccount
from app.repositories.user_repo import UserRepository
from app.schemas.auth import AuthUserRead
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

GOOGLE_VALID_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}

_jwk_client: Optional[PyJWKClient] = None
_jwk_client_url: Optional[str] = None


def get_google_jwk_client() -> PyJWKClient:
    """Return a cached PyJWKClient for the configured Google OIDC JWKS URL.

    Returns:
        Cached PyJWKClient instance bound to Settings.google_jwks_url.
    """
    global _jwk_client, _jwk_client_url
    jwks_url = get_settings().google_jwks_url.strip()
    if _jwk_client is None or _jwk_client_url != jwks_url:
        _jwk_client = PyJWKClient(
            jwks_url,
            cache_keys=True,
            timeout=int(get_settings().google_oauth_timeout_seconds),
        )
        _jwk_client_url = jwks_url
    return _jwk_client


def sanitize_next_path(next_path: Optional[str]) -> str:
    """Validate an internal relative redirect path to prevent Open Redirect attacks.

    Args:
        next_path: Raw `next` query parameter.

    Returns:
        Safe relative path starting with `/` (defaults to `/`).
    """
    if not next_path:
        return "/"
    candidate = next_path.strip()
    if not candidate.startswith("/") or candidate.startswith("//") or "\\" in candidate:
        return "/"
    return candidate


@dataclass(frozen=True)
class GoogleIdentity:
    """Verified Google OIDC user claims extracted from id_token."""

    sub: str
    email: str
    email_verified: bool
    name: str
    picture: Optional[str]


class GoogleOAuthService:
    """Handles Google/Gmail OAuth 2.0 PKCE authorization, token verification, and account linking."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize GoogleOAuthService with an async database session.

        Args:
            session: Active AsyncSession for database transactions.
        """
        self.session = session
        self.user_repo = UserRepository(session)
        self.auth_service = AuthService(session)

    def _require_enabled(self) -> None:
        """Raise 503 if Google OAuth credentials are not configured in environment."""
        settings = get_settings()
        if not settings.google_oauth_enabled:
            raise PlanXError(
                "Google OAuth login is not configured on this server.",
                code="GOOGLE_OAUTH_DISABLED",
                status_code=503,
            )

    def build_authorization_redirect(
        self,
        next_path: Optional[str] = None,
        mode: str = "login",
        link_user_id: Optional[uuid.UUID] = None,
    ) -> Tuple[str, str]:
        """Build the Google OAuth 2.0 consent URL and signed HttpOnly state cookie payload.

        Args:
            next_path: Safe relative frontend path to navigate to after callback.
            mode: 'login' for sign-in/sign-up or 'link' for attaching Google to an existing account.
            link_user_id: Authenticated user UUID when mode == 'link'.

        Returns:
            Tuple of (google_authorize_url, signed_state_cookie_value).
        """
        self._require_enabled()
        settings = get_settings()
        if mode not in ("login", "link"):
            raise ValidationError("OAuth mode must be 'login' or 'link'.")
        if mode == "link" and link_user_id is None:
            raise UnauthorizedError("Must be signed in to link a Google account.")

        state = secrets.token_urlsafe(24)
        nonce = secrets.token_urlsafe(24)
        code_verifier, code_challenge = generate_pkce_pair()
        safe_next = sanitize_next_path(next_path)

        cookie_token = create_signed_state_token(
            {
                "state": state,
                "nonce": nonce,
                "code_verifier": code_verifier,
                "mode": mode,
                "next": safe_next,
                "link_user_id": str(link_user_id) if link_user_id else None,
            },
            expires_seconds=settings.auth_oauth_state_ttl_seconds,
        )

        params = {
            "client_id": settings.google_client_id.strip(),
            "redirect_uri": settings.google_redirect_uri.strip(),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
        return f"{settings.google_auth_url.strip()}?{urlencode(params)}", cookie_token

    async def exchange_code_for_id_token(
        self,
        code: str,
        code_verifier: str,
    ) -> str:
        """Exchange Google authorization code + PKCE verifier for an OIDC id_token.

        Args:
            code: Authorization code from Google callback query string.
            code_verifier: PKCE code verifier stored in state cookie.

        Returns:
            Raw Google OIDC id_token JWT string.

        Raises:
            UnauthorizedError: When the Google token endpoint fails or omits id_token.
        """
        settings = get_settings()
        try:
            async with httpx.AsyncClient(
                timeout=settings.google_oauth_timeout_seconds
            ) as client:
                response = await client.post(
                    settings.google_token_url.strip(),
                    data={
                        "code": code,
                        "client_id": settings.google_client_id.strip(),
                        "client_secret": settings.google_client_secret.strip(),
                        "redirect_uri": settings.google_redirect_uri.strip(),
                        "grant_type": "authorization_code",
                        "code_verifier": code_verifier,
                    },
                )
        except httpx.HTTPError as exc:
            logger.exception("Network error while contacting Google OAuth token endpoint")
            raise UnauthorizedError(
                "Could not contact Google OAuth token endpoint.",
                code="OAUTH_TOKEN_NETWORK_ERROR",
            ) from exc
        if response.status_code != 200:
            logger.warning("Google token exchange failed with status %d", response.status_code)
            raise UnauthorizedError(
                "Failed to exchange Google authorization code.",
                code="OAUTH_TOKEN_EXCHANGE_FAILED",
            )
        body: dict[str, Any] = response.json()
        id_token = body.get("id_token")
        if not id_token or not isinstance(id_token, str):
            raise UnauthorizedError(
                "Google response did not include an id_token.",
                code="OAUTH_MISSING_ID_TOKEN",
            )
        return id_token

    def verify_id_token(self, id_token: str, expected_nonce: str) -> GoogleIdentity:
        """Verify Google OIDC id_token signature (RS256 JWKS), audience, issuer, and nonce.

        Args:
            id_token: Raw JWT string returned by Google token endpoint.
            expected_nonce: Nonce bound to the user's OAuth state cookie.

        Returns:
            Verified GoogleIdentity claims.
        """
        settings = get_settings()
        try:
            signing_key = get_google_jwk_client().get_signing_key_from_jwt(id_token)
            claims: dict[str, Any] = jwt.decode(
                id_token,
                signing_key.key,
                algorithms=["RS256"],
                audience=settings.google_client_id.strip(),
                options={"require": ["sub", "email", "exp", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            logger.warning("Google id_token verification failed: %s", exc)
            raise UnauthorizedError(
                "Google identity token verification failed.",
                code="OAUTH_INVALID_ID_TOKEN",
            ) from exc

        if claims.get("iss") not in GOOGLE_VALID_ISSUERS:
            raise UnauthorizedError("Invalid Google token issuer.", code="OAUTH_INVALID_ISSUER")
        if claims.get("nonce") != expected_nonce:
            raise UnauthorizedError("OAuth nonce mismatch.", code="OAUTH_NONCE_MISMATCH")

        email = str(claims.get("email", "")).strip().lower()
        email_verified = bool(claims.get("email_verified", False))
        if not email or not email_verified:
            raise ForbiddenError(
                "Google account email must be verified.",
                code="OAUTH_EMAIL_UNVERIFIED",
            )

        allowed_domains = settings.google_allowed_domain_list
        if allowed_domains:
            domain = email.split("@")[-1] if "@" in email else ""
            if domain not in allowed_domains:
                raise ForbiddenError(
                    f"Google email domain '{domain}' is not allowed on this workspace.",
                    code="OAUTH_DOMAIN_NOT_ALLOWED",
                )

        name = str(claims.get("name") or email.split("@")[0]).strip()
        picture = claims.get("picture")
        return GoogleIdentity(
            sub=str(claims["sub"]),
            email=email,
            email_verified=email_verified,
            name=name[:120],
            picture=str(picture)[:512] if picture else None,
        )

    async def handle_callback(
        self,
        code: str,
        state: str,
        state_cookie: Optional[str],
        user_agent: Optional[str] = None,
    ) -> Tuple[AuthUserRead, str, str, str]:
        """Complete Google OAuth callback, resolve/link/create user, and issue session tokens.

        Args:
            code: Authorization code from Google redirect.
            state: State parameter from Google redirect.
            state_cookie: Signed HttpOnly OAuth state cookie value.
            user_agent: Optional browser User-Agent string.

        Returns:
            Tuple of (AuthUserRead, access_token, raw_refresh_token, safe_next_path).
        """
        self._require_enabled()
        if not state_cookie:
            raise UnauthorizedError("Missing OAuth state cookie.", code="OAUTH_STATE_INVALID")

        state_data = decode_signed_state_token(state_cookie)
        if not secrets.compare_digest(str(state_data.get("state", "")), state):
            raise UnauthorizedError("OAuth state mismatch.", code="OAUTH_STATE_INVALID")

        id_token = await self.exchange_code_for_id_token(
            code=code,
            code_verifier=str(state_data["code_verifier"]),
        )
        identity = await asyncio.to_thread(
            self.verify_id_token,
            id_token,
            str(state_data["nonce"]),
        )

        mode = str(state_data.get("mode", "login"))
        safe_next = sanitize_next_path(state_data.get("next"))

        if mode == "link":
            link_uid_raw = state_data.get("link_user_id")
            if not link_uid_raw:
                raise UnauthorizedError("Invalid link session state.", code="OAUTH_STATE_INVALID")
            user = await self._link_google_to_user(uuid.UUID(str(link_uid_raw)), identity)
        else:
            user = await self._resolve_or_create_login_user(identity)

        auth_user, access_token, raw_refresh = await self.auth_service.create_session_tokens(
            user, user_agent=user_agent
        )
        return auth_user, access_token, raw_refresh, safe_next

    async def _link_google_to_user(
        self,
        user_id: uuid.UUID,
        identity: GoogleIdentity,
    ) -> User:
        """Attach a verified Google account to an already-authenticated user."""
        user = await self.user_repo.get_user_by_id(user_id, with_oauth=True)
        if user is None or not user.is_active:
            raise UnauthorizedError("Target account not found or inactive.")

        existing_sub = await self.user_repo.get_oauth_account("google", identity.sub)
        if existing_sub is not None:
            if existing_sub.user_id != user.id:
                raise ConflictError(
                    "This Google account is already linked to another planX user."
                )
            return user

        existing_for_user = await self.user_repo.get_user_oauth_account(user.id, "google")
        if existing_for_user is not None:
            raise ConflictError("Your account is already linked to a Google account.")

        self.session.add(
            UserOAuthAccount(
                user_id=user.id,
                provider="google",
                provider_user_id=identity.sub,
                provider_email=identity.email,
            )
        )
        if not user.email:
            email_owner = await self.user_repo.get_user_by_email(identity.email)
            if email_owner is None:
                user.email = identity.email
        if not user.avatar_url and identity.picture:
            user.avatar_url = identity.picture
        await self.session.flush()
        return user

    async def _resolve_or_create_login_user(self, identity: GoogleIdentity) -> User:
        """Resolve an existing user by Google sub or verified email, or create a new user."""
        existing_oauth = await self.user_repo.get_oauth_account("google", identity.sub)
        if existing_oauth is not None:
            user = existing_oauth.user
            if not user.is_active:
                raise ForbiddenError("This account has been deactivated.")
            existing_oauth.provider_email = identity.email
            if not user.avatar_url and identity.picture:
                user.avatar_url = identity.picture
            await self.session.flush()
            return user

        # Safe auto-link by verified email
        existing_by_email = await self.user_repo.get_user_by_email(
            identity.email, with_oauth=True
        )
        if existing_by_email is not None:
            if not existing_by_email.is_active:
                raise ForbiddenError("This account has been deactivated.")
            self.session.add(
                UserOAuthAccount(
                    user_id=existing_by_email.id,
                    provider="google",
                    provider_user_id=identity.sub,
                    provider_email=identity.email,
                )
            )
            if not existing_by_email.avatar_url and identity.picture:
                existing_by_email.avatar_url = identity.picture
            await self.session.flush()
            return existing_by_email

        settings = get_settings()
        human_count = await self.user_repo.count_human_users()
        if human_count > 0 and not settings.auth_allow_signup:
            raise ForbiddenError(
                "Public registration is disabled on this workspace.",
                code="SIGNUP_DISABLED",
            )

        is_first_user = human_count == 0
        email_prefix = identity.email.split("@")[0]
        username = await self.auth_service.generate_unique_username(email_prefix)
        user = User(
            username=username,
            display_name=identity.name,
            email=identity.email,
            password_hash=None,
            avatar_url=identity.picture,
            actor_type="human",
            is_active=True,
            is_admin=is_first_user,
        )
        self.session.add(user)
        await self.session.flush()

        self.session.add(
            UserOAuthAccount(
                user_id=user.id,
                provider="google",
                provider_user_id=identity.sub,
                provider_email=identity.email,
            )
        )
        if is_first_user:
            await self.auth_service.claim_unowned_projects(user.id)
        await self.session.flush()
        return user

    async def unlink_google_account(self, user_id: uuid.UUID) -> AuthUserRead:
        """Unlink Google OAuth from a user, ensuring a local password exists to prevent lockout.

        Args:
            user_id: Authenticated User UUID.

        Returns:
            Updated AuthUserRead DTO.
        """
        user = await self.user_repo.get_user_by_id(user_id, with_oauth=True)
        if user is None:
            raise UnauthorizedError("Account not found.")
        link = await self.user_repo.get_user_oauth_account(user_id, "google")
        if link is None:
            raise ValidationError("Google account is not currently linked.")
        if not user.password_hash:
            raise ConflictError(
                "Set a local password first before unlinking your Google account."
            )
        await self.session.delete(link)
        await self.session.commit()
        self.session.expire(user, ["oauth_accounts"])
        return await self.auth_service.get_me(user_id)
