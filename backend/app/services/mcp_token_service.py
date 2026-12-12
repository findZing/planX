"""Domain service for creating, listing, revoking, and verifying User/Agent MCP tokens."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from app.core.security import generate_mcp_token, hash_opaque_token
from app.models.entities import McpToken, utc_now
from app.repositories.member_repo import MemberRepository
from app.repositories.user_repo import UserRepository
from app.schemas.mcp_token import (
    McpTokenCreate,
    McpTokenCreatedRead,
    McpTokenRead,
)
from app.services.serializers import to_user_summary


def _to_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite datetimes to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _is_token_active(token: McpToken, now: Optional[datetime] = None) -> bool:
    """Evaluate whether an McpToken is currently unrevoked and unexpired."""
    ref = now or utc_now()
    if token.revoked_at is not None:
        return False
    if token.expires_at is not None and _to_utc(token.expires_at) <= ref:
        return False
    return True


def _to_mcp_token_read(token: McpToken) -> McpTokenRead:
    """Serialize an McpToken ORM entity without revealing secrets."""
    actor_summary = to_user_summary(token.actor)
    if actor_summary is None:
        raise ValidationError("McpToken actor relation was not loaded.")
    parsed_project_ids = (
        [uuid.UUID(str(pid)) for pid in token.project_ids]
        if token.project_ids is not None
        else None
    )
    return McpTokenRead(
        id=token.id,
        user_id=token.user_id,
        actor_user_id=token.actor_user_id,
        actor=actor_summary,
        name=token.name,
        token_prefix=token.token_prefix,
        scopes=list(token.scopes),  # type: ignore[arg-type]
        project_ids=parsed_project_ids,
        last_used_at=token.last_used_at,
        expires_at=token.expires_at,
        revoked_at=token.revoked_at,
        created_at=token.created_at,
        is_active=_is_token_active(token),
    )


class McpTokenService:
    """Manages Scoped PATs and Agent Bot API Keys for authenticating /mcp traffic."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize McpTokenService with an async database session.

        Args:
            session: Active AsyncSession for database transactions.
        """
        self.session = session
        self.user_repo = UserRepository(session)
        self.member_repo = MemberRepository(session)

    async def list_tokens(self, owner_user_id: uuid.UUID) -> List[McpTokenRead]:
        """List all MCP tokens owned by a human user.

        Args:
            owner_user_id: Owner human User UUID.

        Returns:
            List of McpTokenRead DTOs ordered newest first.
        """
        tokens = await self.user_repo.list_mcp_tokens(owner_user_id)
        return [_to_mcp_token_read(t) for t in tokens]

    async def create_token(
        self,
        owner_user_id: uuid.UUID,
        payload: McpTokenCreate,
        mcp_endpoint: str,
    ) -> McpTokenCreatedRead:
        """Create a scoped MCP token for either the human user (PAT) or an owned Agent Bot.

        Args:
            owner_user_id: Human User UUID creating the token.
            payload: Token name, optional actor_user_id, scopes, project_ids, and expiry.
            mcp_endpoint: Resolved Streamable HTTP MCP URL for client config snippet.

        Returns:
            McpTokenCreatedRead containing the one-time raw_token and ready-to-paste client_config.
        """
        if not payload.scopes:
            raise ValidationError("At least one MCP scope ('mcp:read' or 'mcp:write') is required.")
        normalized_scopes = sorted(set(payload.scopes))
        if "mcp:write" in normalized_scopes and "mcp:read" not in normalized_scopes:
            normalized_scopes.insert(0, "mcp:read")

        actor_user_id = payload.actor_user_id or owner_user_id
        if actor_user_id != owner_user_id:
            agent = await self.user_repo.get_user_by_id(actor_user_id)
            if agent is None or agent.actor_type != "agent":
                raise NotFoundError("AgentBot", actor_user_id)
            if agent.owner_user_id != owner_user_id:
                raise ForbiddenError("You can only mint MCP tokens for AI Agent Bots you own.")
            if not agent.is_active:
                raise ValidationError("Cannot mint a token for an inactive AI Agent Bot.")

        project_id_strings: Optional[List[str]] = None
        if payload.project_ids is not None:
            if len(payload.project_ids) == 0:
                raise ValidationError(
                    "project_ids cannot be empty; omit or pass null to allow all accessible projects."
                )
            accessible = await self.member_repo.list_user_project_ids(owner_user_id)
            for pid in payload.project_ids:
                if pid not in accessible:
                    raise ForbiddenError(
                        f"You do not have membership access to project '{pid}'."
                    )
            project_id_strings = [str(pid) for pid in dict.fromkeys(payload.project_ids)]

        raw_token, prefix, token_hash = generate_mcp_token()
        expires_at = (
            utc_now() + timedelta(days=payload.expires_in_days)
            if payload.expires_in_days is not None
            else None
        )

        token_row = McpToken(
            user_id=owner_user_id,
            actor_user_id=actor_user_id,
            name=payload.name.strip(),
            token_prefix=prefix,
            token_hash=token_hash,
            scopes=normalized_scopes,
            project_ids=project_id_strings,
            expires_at=expires_at,
        )
        self.session.add(token_row)
        await self.session.commit()

        loaded = await self.user_repo.get_mcp_token_by_id(token_row.id)
        base = _to_mcp_token_read(loaded or token_row)
        client_config = {
            "mcpServers": {
                "planx": {
                    "url": mcp_endpoint,
                    "headers": {
                        "Authorization": f"Bearer {raw_token}",
                    },
                }
            }
        }
        return McpTokenCreatedRead(
            **base.model_dump(),
            raw_token=raw_token,
            mcp_endpoint=mcp_endpoint,
            client_config=client_config,
        )

    async def revoke_token(
        self,
        owner_user_id: uuid.UUID,
        token_id: uuid.UUID,
    ) -> None:
        """Immediately revoke an MCP token owned by the current user.

        Args:
            owner_user_id: Owner human User UUID.
            token_id: Target McpToken UUID.
        """
        token = await self.user_repo.get_mcp_token_by_id(token_id)
        if token is None:
            raise NotFoundError("McpToken", token_id)
        if token.user_id != owner_user_id:
            raise ForbiddenError("You can only revoke your own MCP tokens.")
        if token.revoked_at is None:
            token.revoked_at = utc_now()
            await self.session.commit()

    async def resolve_bearer_token(self, raw_token: str) -> AuthContext:
        """Validate a raw MCP Bearer token and resolve its AuthContext.

        Also updates `last_used_at` (throttled to once per minute) for audit visibility.

        Args:
            raw_token: Raw `plx_live_...` secret from Authorization header.

        Returns:
            Resolved AuthContext bound to the token's actor user, scopes, and project allow-list.

        Raises:
            UnauthorizedError: If token is invalid, revoked, expired, or actor/owner is inactive.
        """
        cleaned = raw_token.strip()
        if not cleaned:
            raise UnauthorizedError("Missing MCP bearer token.", code="MCP_AUTH_REQUIRED")

        token_hash = hash_opaque_token(cleaned)
        token_row = await self.user_repo.get_mcp_token_by_hash(token_hash)
        now = utc_now()
        if token_row is None or not _is_token_active(token_row, now):
            raise UnauthorizedError(
                "Invalid, revoked, or expired MCP token.",
                code="MCP_INVALID_TOKEN",
            )

        actor = token_row.actor
        owner = token_row.owner
        if actor is None or not actor.is_active or owner is None or not owner.is_active:
            raise UnauthorizedError(
                "MCP token owner or agent account is inactive.",
                code="MCP_ACCOUNT_INACTIVE",
            )

        throttle_seconds = get_settings().mcp_last_used_throttle_seconds
        if (
            token_row.last_used_at is None
            or (now - _to_utc(token_row.last_used_at)).total_seconds()
            >= throttle_seconds
        ):
            token_row.last_used_at = now
            await self.session.commit()

        allowed_project_ids = (
            frozenset(uuid.UUID(str(pid)) for pid in token_row.project_ids)
            if token_row.project_ids is not None
            else None
        )
        return AuthContext(
            user_id=actor.id,
            username=actor.username,
            display_name=actor.display_name,
            actor_type=actor.actor_type,
            is_admin=actor.is_admin,
            source="mcp",
            token_owner_user_id=owner.id,
            token_id=token_row.id,
            scopes=frozenset(token_row.scopes or []),
            allowed_project_ids=allowed_project_ids,
        )
