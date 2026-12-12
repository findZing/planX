"""Pydantic schemas for Authentication, User Profiles, Agent Bots, and OAuth status."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ActorType, ORMModel


class UserSummaryRead(ORMModel):
    """Lightweight user/agent projection embedded in Projects, WorkItems, Comments, and Members."""

    id: uuid.UUID
    username: str
    display_name: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    actor_type: ActorType = "human"
    is_active: bool = True


class AuthStatusRead(BaseModel):
    """Public authentication capability flags consumed by Login and Register views."""

    is_initialized: bool
    allow_signup: bool
    google_oauth_enabled: bool


class RegisterRequest(BaseModel):
    """Payload to register a new human account with username and password."""

    username: str = Field(..., min_length=3, max_length=64, pattern="^[a-zA-Z0-9._-]+$")
    display_name: str = Field(..., min_length=1, max_length=120)
    email: Optional[str] = Field(default=None, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    """Payload to authenticate with username or email and password."""

    identifier: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class AuthUserRead(ORMModel):
    """Full profile of the currently authenticated user."""

    id: uuid.UUID
    username: str
    display_name: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    actor_type: ActorType = "human"
    is_active: bool = True
    is_admin: bool = False
    has_password: bool = False
    linked_providers: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class AuthSessionResponse(BaseModel):
    """Response returned on successful login, registration, or token refresh."""

    user: AuthUserRead
    access_token: str
    token_type: str = "bearer"


class UserProfileUpdate(BaseModel):
    """Payload to update the current user's display profile."""

    display_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[str] = Field(default=None, max_length=255)
    avatar_url: Optional[str] = Field(default=None, max_length=512)


class PasswordChangeRequest(BaseModel):
    """Payload to rotate an existing password."""

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


class SetPasswordRequest(BaseModel):
    """Payload for OAuth-only users to establish a local fallback password."""

    new_password: str = Field(..., min_length=6, max_length=128)


class AgentBotCreate(BaseModel):
    """Payload to create a dedicated AI Agent Bot account owned by the current user."""

    username: str = Field(..., min_length=3, max_length=64, pattern="^[a-zA-Z0-9._-]+$")
    display_name: str = Field(..., min_length=1, max_length=120)
    avatar_url: Optional[str] = Field(default=None, max_length=512)


class AgentBotUpdate(BaseModel):
    """Payload to update an owned AI Agent Bot account."""

    display_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    avatar_url: Optional[str] = Field(default=None, max_length=512)
    is_active: Optional[bool] = None


class AgentBotRead(ORMModel):
    """Serialized dedicated AI Agent Bot identity."""

    id: uuid.UUID
    username: str
    display_name: str
    avatar_url: Optional[str] = None
    actor_type: ActorType = "agent"
    is_active: bool = True
    owner_user_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
