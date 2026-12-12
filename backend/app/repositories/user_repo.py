"""Async SQLAlchemy repository for Users, Agent Bots, OAuth Accounts, Sessions, and MCP Tokens."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import McpToken, User, UserOAuthAccount, UserSession


class UserRepository:
    """Data access methods for User, OAuth, Session, and MCP Token entities."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository with an async SQLAlchemy session.

        Args:
            session: Active AsyncSession bound to the current request or task.
        """
        self.session = session

    async def count_human_users(self) -> int:
        """Count total registered human user accounts in the system.

        Returns:
            Number of human user rows.
        """
        stmt = select(func.count(User.id)).where(User.actor_type == "human")
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def get_user_by_id(
        self,
        user_id: uuid.UUID,
        with_oauth: bool = False,
    ) -> Optional[User]:
        """Fetch a User or Agent Bot by UUID.

        Args:
            user_id: Target User UUID.
            with_oauth: Whether to eager-load linked OAuth provider accounts.

        Returns:
            User instance or None.
        """
        stmt = select(User).where(User.id == user_id)
        if with_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_username(
        self,
        username: str,
        with_oauth: bool = False,
    ) -> Optional[User]:
        """Fetch a User by case-insensitive username.

        Args:
            username: Candidate username.
            with_oauth: Whether to eager-load oauth_accounts.

        Returns:
            Matching User instance or None.
        """
        stmt = select(User).where(func.lower(User.username) == username.strip().lower())
        if with_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_email(
        self,
        email: str,
        with_oauth: bool = False,
    ) -> Optional[User]:
        """Fetch a User by case-insensitive email address.

        Args:
            email: Candidate email address.
            with_oauth: Whether to eager-load oauth_accounts.

        Returns:
            Matching User instance or None.
        """
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        if with_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_identifier(
        self,
        identifier: str,
        with_oauth: bool = False,
    ) -> Optional[User]:
        """Fetch a User matching either username or email (case-insensitive).

        Args:
            identifier: Username or email input.
            with_oauth: Whether to eager-load oauth_accounts.

        Returns:
            Matching User instance or None.
        """
        norm = identifier.strip().lower()
        stmt = select(User).where(
            or_(func.lower(User.username) == norm, func.lower(User.email) == norm)
        )
        if with_oauth:
            stmt = stmt.options(selectinload(User.oauth_accounts))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def search_users(
        self,
        query: str,
        owner_user_id: Optional[uuid.UUID] = None,
        limit: int = 20,
    ) -> List[User]:
        """Search active human users and owned agent bots by username, display_name, or email.

        Args:
            query: Case-insensitive substring query.
            owner_user_id: Optional human owner UUID to include their owned agent bots.
            limit: Maximum results to return.

        Returns:
            List of matching active User records.
        """
        q = f"%{query.strip()}%"
        visibility_clause = (
            or_(User.actor_type == "human", User.owner_user_id == owner_user_id)
            if owner_user_id is not None
            else (User.actor_type == "human")
        )
        stmt = (
            select(User)
            .where(
                User.is_active.is_(True),
                visibility_clause,
                or_(
                    User.username.ilike(q),
                    User.display_name.ilike(q),
                    User.email.ilike(q),
                ),
            )
            .order_by(User.actor_type.desc(), User.display_name.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_owned_agents(self, owner_user_id: uuid.UUID) -> List[User]:
        """List all AI Agent Bot accounts owned by a human user.

        Args:
            owner_user_id: Owner human User UUID.

        Returns:
            Ordered list of agent User records.
        """
        stmt = (
            select(User)
            .where(User.actor_type == "agent", User.owner_user_id == owner_user_id)
            .order_by(User.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_oauth_account(
        self,
        provider: str,
        provider_user_id: str,
    ) -> Optional[UserOAuthAccount]:
        """Fetch an OAuth link by provider name and external subject ID.

        Args:
            provider: OAuth provider key (e.g. 'google').
            provider_user_id: Immutable provider subject identifier.

        Returns:
            UserOAuthAccount with eager-loaded user, or None.
        """
        stmt = (
            select(UserOAuthAccount)
            .where(
                UserOAuthAccount.provider == provider,
                UserOAuthAccount.provider_user_id == provider_user_id,
            )
            .options(selectinload(UserOAuthAccount.user).selectinload(User.oauth_accounts))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_oauth_account(
        self,
        user_id: uuid.UUID,
        provider: str,
    ) -> Optional[UserOAuthAccount]:
        """Fetch a specific OAuth provider link belonging to a user.

        Args:
            user_id: Target User UUID.
            provider: OAuth provider key (e.g. 'google').

        Returns:
            UserOAuthAccount or None.
        """
        stmt = select(UserOAuthAccount).where(
            UserOAuthAccount.user_id == user_id,
            UserOAuthAccount.provider == provider,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session_by_hash(self, refresh_token_hash: str) -> Optional[UserSession]:
        """Fetch a refresh session by its SHA-256 token hash.

        Args:
            refresh_token_hash: SHA-256 hex digest of the raw refresh token.

        Returns:
            UserSession with eager-loaded user, or None.
        """
        stmt = (
            select(UserSession)
            .where(UserSession.refresh_token_hash == refresh_token_hash)
            .options(selectinload(UserSession.user).selectinload(User.oauth_accounts))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_user_sessions(self, user_id: uuid.UUID) -> List[UserSession]:
        """List all refresh sessions belonging to a user.

        Args:
            user_id: Target User UUID.

        Returns:
            List of UserSession instances.
        """
        stmt = select(UserSession).where(UserSession.user_id == user_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_mcp_tokens(self, user_id: uuid.UUID) -> List[McpToken]:
        """List all MCP tokens created by a human user, newest first.

        Args:
            user_id: Owner human User UUID.

        Returns:
            List of McpToken records with eager-loaded actor User.
        """
        stmt = (
            select(McpToken)
            .where(McpToken.user_id == user_id)
            .options(selectinload(McpToken.actor), selectinload(McpToken.owner))
            .order_by(McpToken.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_mcp_token_by_id(self, token_id: uuid.UUID) -> Optional[McpToken]:
        """Fetch an MCP token by UUID with actor and owner loaded.

        Args:
            token_id: Target McpToken UUID.

        Returns:
            McpToken instance or None.
        """
        stmt = (
            select(McpToken)
            .where(McpToken.id == token_id)
            .options(selectinload(McpToken.actor), selectinload(McpToken.owner))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_mcp_token_by_hash(self, token_hash: str) -> Optional[McpToken]:
        """Fetch an MCP token by its SHA-256 hash for bearer authentication.

        Args:
            token_hash: 64-character SHA-256 hex digest.

        Returns:
            McpToken instance with actor and owner loaded, or None.
        """
        stmt = (
            select(McpToken)
            .where(McpToken.token_hash == token_hash)
            .options(selectinload(McpToken.actor), selectinload(McpToken.owner))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
