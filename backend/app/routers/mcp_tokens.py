"""REST API v1 endpoints for managing User/Agent Scoped MCP Bearer Tokens."""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.db.session import get_db_session
from app.routers.deps import get_current_actor
from app.schemas.mcp_token import (
    McpTokenCreate,
    McpTokenCreatedRead,
    McpTokenRead,
)
from app.services.mcp_token_service import McpTokenService

router = APIRouter(tags=["mcp-tokens"])


@router.get("/mcp-tokens", response_model=List[McpTokenRead])
async def list_mcp_tokens(
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> List[McpTokenRead]:
    """List all MCP tokens created by the currently authenticated user.

    Args:
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        List of McpTokenRead metadata objects.
    """
    return await McpTokenService(session).list_tokens(actor.user_id)


@router.post(
    "/mcp-tokens",
    response_model=McpTokenCreatedRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_mcp_token(
    payload: McpTokenCreate,
    request: Request,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> McpTokenCreatedRead:
    """Mint a new Personal Access Token or Agent Bot API Key for /mcp access.

    Args:
        payload: Token name, optional actor_user_id, scopes, project_ids, and expiry.
        request: Incoming request used to derive the canonical /mcp endpoint URL.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        McpTokenCreatedRead containing the one-time raw_token and client_config JSON.
    """
    base_url = str(request.base_url).rstrip("/")
    mcp_endpoint = f"{base_url}/mcp"
    return await McpTokenService(session).create_token(
        owner_user_id=actor.user_id,
        payload=payload,
        mcp_endpoint=mcp_endpoint,
    )


@router.delete("/mcp-tokens/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_mcp_token(
    token_id: uuid.UUID,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Immediately revoke an owned MCP token.

    Args:
        token_id: Target McpToken UUID.
        actor: Authenticated AuthContext.
        session: Async DB session.
    """
    await McpTokenService(session).revoke_token(actor.user_id, token_id)
