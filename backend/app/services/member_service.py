"""Domain service for managing Project members and RBAC roles."""

from __future__ import annotations

import uuid
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.entities import ProjectMember
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.user_repo import UserRepository
from app.schemas.member import (
    ProjectMemberAdd,
    ProjectMemberRead,
    ProjectMemberUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.serializers import to_user_summary


def _to_member_read(member: ProjectMember) -> ProjectMemberRead:
    """Serialize a ProjectMember ORM record with its embedded UserSummaryRead."""
    summary = to_user_summary(member.user)
    if summary is None:
        raise ValidationError("ProjectMember user relation was not loaded.")
    return ProjectMemberRead(
        id=member.id,
        project_id=member.project_id,
        user_id=member.user_id,
        role=member.role,  # type: ignore[arg-type]
        joined_at=member.joined_at,
        user=summary,
    )


class MemberService:
    """Business logic for listing, adding, updating, and removing Project members."""

    def __init__(self, session: AsyncSession, actor: AuthContext) -> None:
        """Initialize MemberService for an authenticated actor.

        Args:
            session: Active AsyncSession.
            actor: Authenticated AuthContext.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.user_repo = UserRepository(session)
        self.member_repo = MemberRepository(session)

    async def list_members(self, project_id: uuid.UUID) -> List[ProjectMemberRead]:
        """List all human and agent members of a Project.

        Args:
            project_id: Target Project UUID.

        Returns:
            Ordered list of ProjectMemberRead DTOs.
        """
        await self.authz.require_read(project_id)
        members = await self.member_repo.list_project_members(project_id)
        return [_to_member_read(m) for m in members]

    async def add_member(
        self,
        project_id: uuid.UUID,
        payload: ProjectMemberAdd,
    ) -> ProjectMemberRead:
        """Add an existing human user or owned AI Agent Bot to a Project (owner-only).

        Args:
            project_id: Target Project UUID.
            payload: Member user_id or username/email identifier plus role.

        Returns:
            Created ProjectMemberRead DTO.
        """
        await self.authz.require_owner(project_id)
        project = await self.project_repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)

        target_user = None
        if payload.user_id is not None:
            target_user = await self.user_repo.get_user_by_id(payload.user_id)
        elif payload.identifier and payload.identifier.strip():
            target_user = await self.user_repo.get_user_by_identifier(payload.identifier)
        else:
            raise ValidationError("Provide either user_id or identifier (username/email).")

        if target_user is None or not target_user.is_active:
            raise NotFoundError("User", payload.user_id or payload.identifier)

        if target_user.actor_type == "agent" and target_user.owner_user_id != self.actor.user_id:
            raise ForbiddenError("You can only add AI Agent Bots that you own.")

        existing = await self.member_repo.get_membership(project_id, target_user.id)
        if existing is not None:
            raise ConflictError(
                f"User '{target_user.username}' is already a member of this project."
            )

        role = payload.role
        if target_user.actor_type == "agent" and role == "owner":
            raise ValidationError("AI Agent Bots cannot be assigned the 'owner' role.")

        membership = ProjectMember(
            project_id=project_id,
            user_id=target_user.id,
            role=role,
        )
        self.session.add(membership)
        await self.session.commit()
        loaded = await self.member_repo.get_membership(project_id, target_user.id)

        event_broadcaster.grant_project_access(target_user.id, str(project_id))
        recipient_ids = await self.member_repo.list_project_member_user_ids(project_id)
        await event_broadcaster.publish(
            "member",
            "created",
            str(project_id),
            str(target_user.id),
            recipient_user_ids=recipient_ids,
        )
        return _to_member_read(loaded or membership)

    async def update_member_role(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
        payload: ProjectMemberUpdate,
    ) -> ProjectMemberRead:
        """Update a member's RBAC role while protecting the last Project owner.

        Args:
            project_id: Target Project UUID.
            user_id: Member User UUID.
            payload: Desired new role.

        Returns:
            Updated ProjectMemberRead DTO.
        """
        await self.authz.require_owner(project_id)
        membership = await self.member_repo.get_membership(project_id, user_id)
        if membership is None:
            raise NotFoundError("ProjectMember", user_id)

        if membership.user.actor_type == "agent" and payload.role == "owner":
            raise ValidationError("AI Agent Bots cannot be assigned the 'owner' role.")

        if membership.role == "owner" and payload.role != "owner":
            owner_count = await self.member_repo.count_project_owners(project_id)
            if owner_count <= 1:
                raise ConflictError("Cannot demote the last remaining owner of the project.")

        membership.role = payload.role
        await self.session.commit()
        loaded = await self.member_repo.get_membership(project_id, user_id)

        recipient_ids = await self.member_repo.list_project_member_user_ids(project_id)
        await event_broadcaster.publish(
            "member",
            "updated",
            str(project_id),
            str(user_id),
            recipient_user_ids=recipient_ids,
        )
        return _to_member_read(loaded or membership)

    async def remove_member(
        self,
        project_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> None:
        """Remove a member from a Project (owner can remove anyone; users may leave themselves).

        Args:
            project_id: Target Project UUID.
            user_id: Member User UUID to remove.
        """
        if user_id == self.actor.user_id:
            await self.authz.require_read(project_id)
        else:
            await self.authz.require_owner(project_id)

        membership = await self.member_repo.get_membership(project_id, user_id)
        if membership is None:
            raise NotFoundError("ProjectMember", user_id)

        if membership.role == "owner":
            owner_count = await self.member_repo.count_project_owners(project_id)
            if owner_count <= 1:
                raise ConflictError("Cannot remove the last remaining owner of the project.")

        recipient_ids = await self.member_repo.list_project_member_user_ids(project_id)
        await self.session.delete(membership)
        await self.session.commit()

        event_broadcaster.revoke_project_access(user_id, str(project_id))
        await event_broadcaster.publish(
            "member",
            "deleted",
            str(project_id),
            str(user_id),
            recipient_user_ids=recipient_ids,
        )
