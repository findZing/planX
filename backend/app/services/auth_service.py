"""Domain service for User authentication, sessions, profiles, legacy seeding, and Agent Bots."""

from __future__ import annotations

import asyncio
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.models.entities import ProjectMember, User, UserSession, utc_now
from app.repositories.member_repo import MemberRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    AgentBotCreate,
    AgentBotRead,
    AgentBotUpdate,
    AuthStatusRead,
    AuthUserRead,
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    SetPasswordRequest,
    UserProfileUpdate,
    UserSummaryRead,
)
from app.services.serializers import to_auth_user_read, to_user_summary

logger = logging.getLogger(__name__)
USERNAME_SANITIZE_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def _to_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite timestamps into timezone-aware UTC datetimes."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class AuthService:
    """Business logic for User registration, login, refresh sessions, profiles, and Agent Bots."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize AuthService with an async database session.

        Args:
            session: Active AsyncSession for database transactions.
        """
        self.session = session
        self.user_repo = UserRepository(session)
        self.member_repo = MemberRepository(session)

    async def get_auth_status(self) -> AuthStatusRead:
        """Return public authentication capabilities for Login/Register screens.

        Returns:
            AuthStatusRead with initialization, signup, and Google OAuth flags.
        """
        settings = get_settings()
        human_count = await self.user_repo.count_human_users()
        return AuthStatusRead(
            is_initialized=human_count > 0,
            allow_signup=settings.auth_allow_signup or human_count == 0,
            google_oauth_enabled=settings.google_oauth_enabled,
        )

    async def claim_unowned_projects(self, user_id: uuid.UUID) -> int:
        """Assign all legacy Projects with zero members to the given user as 'owner'.

        Args:
            user_id: Target owner User UUID.

        Returns:
            Count of newly claimed legacy projects.
        """
        unowned = await self.member_repo.list_unowned_projects()
        for project in unowned:
            self.session.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=user_id,
                    role="owner",
                )
            )
        if unowned:
            await self.session.flush()
        return len(unowned)

    async def ensure_legacy_owner_seeded(self) -> Optional[User]:
        """Ensure the configured legacy owner account exists and owns all unowned projects.

        Reads LEGACY_OWNER_USERNAME and LEGACY_OWNER_PASSWORD from environment settings.
        No credentials are hardcoded in source code.

        Returns:
            The legacy owner User if configured, or None when env vars are unset.
        """
        settings = get_settings()
        username = settings.legacy_owner_username.strip()
        password = settings.legacy_owner_password
        if not username or not password:
            return None

        user = await self.user_repo.get_user_by_username(username)
        created = False
        if user is None:
            pw_hash = await asyncio.to_thread(hash_password, password)
            user = User(
                username=username,
                display_name=username,
                email=None,
                password_hash=pw_hash,
                actor_type="human",
                is_active=True,
                is_admin=True,
            )
            self.session.add(user)
            await self.session.flush()
            created = True

        claimed = await self.claim_unowned_projects(user.id)
        if created or claimed > 0:
            await self.session.commit()
            logger.info(
                "Legacy owner bootstrap ready for '%s' (created=%s, claimed_projects=%d)",
                user.username,
                created,
                claimed,
            )
        return user

    async def create_session_tokens(
        self,
        user: User,
        user_agent: Optional[str] = None,
    ) -> Tuple[AuthUserRead, str, str]:
        """Issue a fresh JWT access token and persisted refresh token for a User.

        Args:
            user: Authenticated active User entity.
            user_agent: Optional client User-Agent string for session auditing.

        Returns:
            Tuple of (AuthUserRead, access_token_jwt, raw_refresh_token).
        """
        settings = get_settings()
        raw_refresh, refresh_hash = generate_refresh_token()
        expires_at = utc_now() + timedelta(days=settings.auth_refresh_token_expire_days)
        session_row = UserSession(
            user_id=user.id,
            refresh_token_hash=refresh_hash,
            user_agent=(user_agent or "")[:255] or None,
            expires_at=expires_at,
        )
        self.session.add(session_row)
        await self.session.commit()

        loaded = await self.user_repo.get_user_by_id(user.id, with_oauth=True)
        access_token = create_access_token(user.id, user.username)
        return to_auth_user_read(loaded or user), access_token, raw_refresh

    async def register(
        self,
        payload: RegisterRequest,
        user_agent: Optional[str] = None,
    ) -> Tuple[AuthUserRead, str, str]:
        """Register a new human account and open an authenticated session.

        Args:
            payload: Registration details (username, display_name, optional email, password).
            user_agent: Optional client User-Agent string.

        Returns:
            Tuple of (AuthUserRead, access_token_jwt, raw_refresh_token).

        Raises:
            ForbiddenError: When public signup is disabled and users already exist.
            ConflictError: When username or email is already taken.
        """
        settings = get_settings()
        human_count = await self.user_repo.count_human_users()
        if human_count > 0 and not settings.auth_allow_signup:
            raise ForbiddenError(
                "Public registration is disabled on this workspace.",
                code="SIGNUP_DISABLED",
            )

        username = payload.username.strip()
        email = payload.email.strip().lower() if payload.email and payload.email.strip() else None

        if await self.user_repo.get_user_by_username(username) is not None:
            raise ConflictError(f"Username '{username}' is already taken.")
        if email and await self.user_repo.get_user_by_email(email) is not None:
            raise ConflictError(f"Email '{email}' is already registered.")

        is_first_user = human_count == 0
        pw_hash = await asyncio.to_thread(hash_password, payload.password)
        user = User(
            username=username,
            display_name=payload.display_name.strip(),
            email=email,
            password_hash=pw_hash,
            actor_type="human",
            is_active=True,
            is_admin=is_first_user,
        )
        self.session.add(user)
        await self.session.flush()

        if is_first_user:
            await self.claim_unowned_projects(user.id)

        return await self.create_session_tokens(user, user_agent=user_agent)

    async def login(
        self,
        payload: LoginRequest,
        user_agent: Optional[str] = None,
    ) -> Tuple[AuthUserRead, str, str]:
        """Authenticate a human user using username or email plus password.

        Args:
            payload: Login credentials.
            user_agent: Optional client User-Agent string.

        Returns:
            Tuple of (AuthUserRead, access_token_jwt, raw_refresh_token).

        Raises:
            UnauthorizedError: If credentials are invalid or the account is inactive.
        """
        user = await self.user_repo.get_user_by_identifier(
            payload.identifier, with_oauth=True
        )
        password_ok = (
            await asyncio.to_thread(verify_password, payload.password, user.password_hash)
            if user is not None and user.actor_type == "human" and user.is_active
            else False
        )
        if user is None or not password_ok:
            raise UnauthorizedError(
                "Invalid username/email or password.",
                code="INVALID_CREDENTIALS",
            )
        return await self.create_session_tokens(user, user_agent=user_agent)

    async def refresh_session(
        self,
        raw_refresh_token: Optional[str],
        user_agent: Optional[str] = None,
    ) -> Tuple[AuthUserRead, str, str]:
        """Rotate a valid refresh token and mint a new access + refresh token pair.

        Args:
            raw_refresh_token: Raw refresh token from HttpOnly cookie.
            user_agent: Optional client User-Agent string.

        Returns:
            Tuple of (AuthUserRead, new_access_token_jwt, new_raw_refresh_token).

        Raises:
            UnauthorizedError: If refresh token is missing, unknown, revoked, or expired.
        """
        if not raw_refresh_token:
            raise UnauthorizedError("Refresh token missing.", code="REFRESH_REQUIRED")

        token_hash = hash_opaque_token(raw_refresh_token)
        session_row = await self.user_repo.get_session_by_hash(token_hash)
        now = utc_now()
        if (
            session_row is None
            or session_row.revoked_at is not None
            or _to_utc(session_row.expires_at) <= now
            or session_row.user is None
            or not session_row.user.is_active
        ):
            raise UnauthorizedError(
                "Session has expired. Please sign in again.",
                code="SESSION_EXPIRED",
            )

        session_row.revoked_at = now
        return await self.create_session_tokens(session_row.user, user_agent=user_agent)

    async def logout(self, raw_refresh_token: Optional[str]) -> None:
        """Revoke the current refresh session if present.

        Args:
            raw_refresh_token: Optional raw refresh token from cookie.
        """
        if not raw_refresh_token:
            return
        session_row = await self.user_repo.get_session_by_hash(
            hash_opaque_token(raw_refresh_token)
        )
        if session_row is not None and session_row.revoked_at is None:
            session_row.revoked_at = utc_now()
            await self.session.commit()

    async def get_me(self, user_id: uuid.UUID) -> AuthUserRead:
        """Fetch the authenticated user's profile DTO.

        Args:
            user_id: Authenticated User UUID.

        Returns:
            AuthUserRead DTO.
        """
        user = await self.user_repo.get_user_by_id(user_id, with_oauth=True)
        if user is None or not user.is_active:
            raise UnauthorizedError("Account not found or inactive.")
        return to_auth_user_read(user)

    async def update_profile(
        self,
        user_id: uuid.UUID,
        payload: UserProfileUpdate,
    ) -> AuthUserRead:
        """Update display_name, email, or avatar_url for the authenticated user.

        Args:
            user_id: Authenticated User UUID.
            payload: Partial profile update fields.

        Returns:
            Updated AuthUserRead DTO.
        """
        user = await self.user_repo.get_user_by_id(user_id, with_oauth=True)
        if user is None:
            raise NotFoundError("User", user_id)

        if payload.display_name is not None:
            user.display_name = payload.display_name.strip()
        if payload.avatar_url is not None:
            user.avatar_url = payload.avatar_url.strip() or None
        if payload.email is not None:
            normalized_email = payload.email.strip().lower() or None
            if normalized_email and normalized_email != (user.email or "").lower():
                existing = await self.user_repo.get_user_by_email(normalized_email)
                if existing is not None and existing.id != user.id:
                    raise ConflictError(f"Email '{normalized_email}' is already registered.")
            user.email = normalized_email

        await self.session.commit()
        loaded = await self.user_repo.get_user_by_id(user.id, with_oauth=True)
        return to_auth_user_read(loaded or user)

    async def change_password(
        self,
        user_id: uuid.UUID,
        payload: PasswordChangeRequest,
    ) -> None:
        """Verify current password, store new hash, and revoke other refresh sessions.

        Args:
            user_id: Authenticated User UUID.
            payload: Current and new passwords.
        """
        user = await self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise NotFoundError("User", user_id)
        if not user.password_hash:
            raise ValidationError(
                "Account has no local password yet. Use Set Password instead."
            )
        if not await asyncio.to_thread(verify_password, payload.current_password, user.password_hash):
            raise UnauthorizedError(
                "Current password is incorrect.",
                code="INVALID_CREDENTIALS",
            )
        user.password_hash = await asyncio.to_thread(hash_password, payload.new_password)
        now = utc_now()
        for sess in await self.user_repo.list_user_sessions(user_id):
            if sess.revoked_at is None:
                sess.revoked_at = now
        await self.session.commit()

    async def set_password(
        self,
        user_id: uuid.UUID,
        payload: SetPasswordRequest,
    ) -> AuthUserRead:
        """Set a local fallback password for OAuth-only users.

        Args:
            user_id: Authenticated User UUID.
            payload: Desired new password.

        Returns:
            Updated AuthUserRead DTO with has_password=True.
        """
        user = await self.user_repo.get_user_by_id(user_id, with_oauth=True)
        if user is None:
            raise NotFoundError("User", user_id)
        if user.password_hash:
            raise ConflictError("Account already has a password. Use Change Password instead.")
        user.password_hash = await asyncio.to_thread(hash_password, payload.new_password)
        await self.session.commit()
        loaded = await self.user_repo.get_user_by_id(user.id, with_oauth=True)
        return to_auth_user_read(loaded or user)

    async def search_users(
        self,
        actor: AuthContext,
        query: str,
    ) -> List[UserSummaryRead]:
        """Search active users (and the actor's owned agent bots) for member invitations.

        Args:
            actor: Current authenticated user context.
            query: Search string.

        Returns:
            List of UserSummaryRead matches.
        """
        cleaned = query.strip()
        if not cleaned:
            return []
        users = await self.user_repo.search_users(
            cleaned, owner_user_id=actor.user_id, limit=20
        )
        return [summary for u in users if (summary := to_user_summary(u)) is not None]

    # Dedicated Agent Bot Accounts (users.actor_type = 'agent')
    async def list_agent_bots(self, owner_user_id: uuid.UUID) -> List[AgentBotRead]:
        """List all AI Agent Bot accounts owned by a human user.

        Args:
            owner_user_id: Owner human User UUID.

        Returns:
            List of AgentBotRead DTOs.
        """
        agents = await self.user_repo.list_owned_agents(owner_user_id)
        return [AgentBotRead.model_validate(a) for a in agents]

    async def create_agent_bot(
        self,
        owner_user_id: uuid.UUID,
        payload: AgentBotCreate,
    ) -> AgentBotRead:
        """Create a dedicated AI Agent Bot identity (`actor_type='agent'`) owned by a human user.

        Args:
            owner_user_id: Owner human User UUID.
            payload: Agent bot username, display_name, and optional avatar_url.

        Returns:
            Created AgentBotRead DTO.
        """
        username = payload.username.strip()
        if await self.user_repo.get_user_by_username(username) is not None:
            raise ConflictError(f"Username '{username}' is already taken.")

        bot = User(
            username=username,
            display_name=payload.display_name.strip(),
            email=None,
            password_hash=None,
            avatar_url=payload.avatar_url.strip() if payload.avatar_url else None,
            actor_type="agent",
            is_active=True,
            is_admin=False,
            owner_user_id=owner_user_id,
        )
        self.session.add(bot)
        await self.session.commit()
        return AgentBotRead.model_validate(bot)

    async def update_agent_bot(
        self,
        owner_user_id: uuid.UUID,
        bot_id: uuid.UUID,
        payload: AgentBotUpdate,
    ) -> AgentBotRead:
        """Update display name, avatar, or active status of an owned AI Agent Bot.

        Args:
            owner_user_id: Owner human User UUID.
            bot_id: Target Agent Bot UUID.
            payload: Partial update payload.

        Returns:
            Updated AgentBotRead DTO.
        """
        bot = await self.user_repo.get_user_by_id(bot_id)
        if bot is None or bot.actor_type != "agent":
            raise NotFoundError("AgentBot", bot_id)
        if bot.owner_user_id != owner_user_id:
            raise ForbiddenError("You can only modify AI Agent Bots that you own.")

        if payload.display_name is not None:
            bot.display_name = payload.display_name.strip()
        if payload.avatar_url is not None:
            bot.avatar_url = payload.avatar_url.strip() or None
        if payload.is_active is not None:
            bot.is_active = payload.is_active

        await self.session.commit()
        return AgentBotRead.model_validate(bot)

    async def delete_agent_bot(
        self,
        owner_user_id: uuid.UUID,
        bot_id: uuid.UUID,
    ) -> None:
        """Permanently delete an owned AI Agent Bot along with its memberships and tokens.

        Args:
            owner_user_id: Owner human User UUID.
            bot_id: Target Agent Bot UUID.
        """
        bot = await self.user_repo.get_user_by_id(bot_id)
        if bot is None or bot.actor_type != "agent":
            raise NotFoundError("AgentBot", bot_id)
        if bot.owner_user_id != owner_user_id:
            raise ForbiddenError("You can only delete AI Agent Bots that you own.")
        await self.session.delete(bot)
        await self.session.commit()

    async def generate_unique_username(self, seed: str) -> str:
        """Generate a clean unique username derived from an email prefix or display name.

        Args:
            seed: Raw string (typically Google email local-part).

        Returns:
            Available username matching `^[a-zA-Z0-9._-]{3,64}$`.
        """
        base = USERNAME_SANITIZE_RE.sub("", seed.lower()).strip("._-")
        if len(base) < 3:
            base = f"user_{base or 'planx'}"
        base = base[:48]
        candidate = base
        counter = 1
        while await self.user_repo.get_user_by_username(candidate) is not None:
            suffix = f"_{counter}"
            candidate = f"{base[: 64 - len(suffix)]}{suffix}"
            counter += 1
        return candidate
