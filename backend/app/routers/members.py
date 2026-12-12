"""REST API v1 endpoints for Project membership and RBAC role management."""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.db.session import get_db_session
from app.routers.deps import get_current_actor
from app.schemas.member import (
    ProjectMemberAdd,
    ProjectMemberRead,
    ProjectMemberUpdate,
)
from app.services.member_service import MemberService

router = APIRouter(tags=["members"])


@router.get("/projects/{project_id}/members", response_model=List[ProjectMemberRead])
async def list_project_members(
    project_id: uuid.UUID,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> List[ProjectMemberRead]:
    """List all human and AI Agent members of a Project.

    Args:
        project_id: Target Project UUID.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        List of ProjectMemberRead DTOs.
    """
    return await MemberService(session, actor).list_members(project_id)


@router.post(
    "/projects/{project_id}/members",
    response_model=ProjectMemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_project_member(
    project_id: uuid.UUID,
    payload: ProjectMemberAdd,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> ProjectMemberRead:
    """Add an existing user or owned AI Agent Bot to a Project (owner-only).

    Args:
        project_id: Target Project UUID.
        payload: User identifier/UUID and desired project role.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Created ProjectMemberRead DTO.
    """
    return await MemberService(session, actor).add_member(project_id, payload)


@router.patch(
    "/projects/{project_id}/members/{user_id}",
    response_model=ProjectMemberRead,
)
async def update_project_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: ProjectMemberUpdate,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> ProjectMemberRead:
    """Update a Project member's role (owner-only; protects the last owner).

    Args:
        project_id: Target Project UUID.
        user_id: Target member User UUID.
        payload: Desired new role.
        actor: Authenticated AuthContext.
        session: Async DB session.

    Returns:
        Updated ProjectMemberRead DTO.
    """
    return await MemberService(session, actor).update_member_role(
        project_id, user_id, payload
    )


@router.delete(
    "/projects/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_project_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    actor: AuthContext = Depends(get_current_actor),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Remove a member from a Project (owner can remove others; users can leave themselves).

    Args:
        project_id: Target Project UUID.
        user_id: Target member User UUID.
        actor: Authenticated AuthContext.
        session: Async DB session.
    """
    await MemberService(session, actor).remove_member(project_id, user_id)
