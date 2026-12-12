"""Pydantic schemas for Scoped MCP Personal Access Tokens and Agent API Keys."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.auth import UserSummaryRead
from app.schemas.common import McpScope, ORMModel


class McpTokenCreate(BaseModel):
    """Payload to mint a new user-scoped or agent-scoped MCP Bearer token."""

    name: str = Field(..., min_length=1, max_length=120)
    actor_user_id: Optional[uuid.UUID] = None
    scopes: List[McpScope] = Field(default_factory=lambda: ["mcp:read", "mcp:write"])
    project_ids: Optional[List[uuid.UUID]] = None
    expires_in_days: Optional[int] = Field(default=90, ge=1, le=3650)


class McpTokenRead(ORMModel):
    """Metadata view of an existing MCP token (never exposes raw secret or hash)."""

    id: uuid.UUID
    user_id: uuid.UUID
    actor_user_id: uuid.UUID
    actor: UserSummaryRead
    name: str
    token_prefix: str
    scopes: List[McpScope]
    project_ids: Optional[List[uuid.UUID]] = None
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    created_at: datetime
    is_active: bool = True


class McpTokenCreatedRead(McpTokenRead):
    """One-time response returned immediately upon token creation with raw secret & client config."""

    raw_token: str
    mcp_endpoint: str
    client_config: Dict[str, Any]
