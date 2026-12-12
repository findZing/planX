"""Pydantic schemas for Project membership and RBAC role assignments."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.auth import UserSummaryRead
from app.schemas.common import ORMModel, ProjectRole


class ProjectMemberAdd(BaseModel):
    """Payload to add an existing human or agent user to a Project."""

    user_id: Optional[uuid.UUID] = None
    identifier: Optional[str] = None
    role: ProjectRole = "editor"


class ProjectMemberUpdate(BaseModel):
    """Payload to change a Project member's role."""

    role: ProjectRole


class ProjectMemberRead(ORMModel):
    """Serialized Project member record with embedded user summary."""

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    role: ProjectRole
    joined_at: datetime
    user: UserSummaryRead
