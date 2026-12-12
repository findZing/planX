"""Domain service for Project CRUD, membership scoping, filtering, and lifecycle updates."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.entities import Project, ProjectMember, utc_now
from app.repositories.member_repo import MemberRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.serializers import to_project_read
from app.services.timeline import (
    resolve_date_update,
    validate_date_order,
    validate_project_shrink,
)


class ProjectService:
    """Business logic for managing planX Projects with per-user RBAC scoping."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize ProjectService with an async database session and optional actor.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing RBAC and token scopes.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.repo = ProjectRepository(session)
        self.member_repo = MemberRepository(session)

    async def list_projects(
        self,
        include_archived: bool = False,
        starred_only: bool = False,
        archived_only: bool = False,
        search: Optional[str] = None,
        sort_by: str = "last_opened",
    ) -> List[ProjectRead]:
        """List projects accessible to the authenticated actor matching filter/sort parameters.

        Args:
            include_archived: Include archived projects when listing all.
            starred_only: Return only starred projects.
            archived_only: Return only archived projects.
            search: Optional case-insensitive search substring.
            sort_by: Sort mode ('last_opened', 'updated', 'name').

        Returns:
            Serialized list of ProjectRead summaries scoped to actor membership.
        """
        actor = self.authz.require_actor()
        self.authz.require_scope("mcp:read")
        projects = await self.repo.list_projects(
            include_archived=include_archived,
            starred_only=starred_only,
            archived_only=archived_only,
            search=search,
            sort_by=sort_by,
            user_id=actor.user_id,
            allowed_project_ids=actor.allowed_project_ids,
        )
        return [to_project_read(p, current_user_id=actor.user_id) for p in projects]

    async def create_project(self, payload: ProjectCreate) -> ProjectRead:
        """Create a new Project and register the creator (and token owner if agent) as owner.

        Args:
            payload: Project creation schema.

        Returns:
            Serialized ProjectRead DTO.

        Side Effects:
            Commits Project + ProjectMember rows and notifies authorized SSE clients.
        """
        actor = self.authz.require_actor()
        self.authz.require_can_create_project()
        validate_date_order(payload.start_date, payload.end_date, "Project")

        project = Project(
            name=payload.name.strip(),
            description=payload.description,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
        self.session.add(project)
        await self.session.flush()

        # If created by a dedicated agent bot, attach its human owner as 'owner' and the bot as 'agent'.
        if (
            actor.actor_type == "agent"
            and actor.token_owner_user_id is not None
            and actor.token_owner_user_id != actor.user_id
        ):
            self.session.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=actor.token_owner_user_id,
                    role="owner",
                )
            )
            self.session.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=actor.user_id,
                    role="agent",
                )
            )
            event_broadcaster.grant_project_access(actor.token_owner_user_id, str(project.id))
            recipients = {actor.token_owner_user_id, actor.user_id}
        else:
            self.session.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=actor.user_id,
                    role="owner",
                )
            )
            recipients = {actor.user_id}

        event_broadcaster.grant_project_access(actor.user_id, str(project.id))
        await self.session.commit()
        loaded = await self.repo.get_project(project.id, with_children=True)
        await event_broadcaster.publish(
            "project",
            "created",
            str(project.id),
            str(project.id),
            recipient_user_ids=recipients,
        )
        return to_project_read(loaded or project, current_user_id=actor.user_id)

    async def get_project(
        self,
        project_id: uuid.UUID,
        touch_opened: bool = False,
    ) -> ProjectRead:
        """Retrieve a single Project after verifying membership read access.

        Args:
            project_id: Target Project UUID.
            touch_opened: Whether to update last_opened_at timestamp.

        Returns:
            Serialized ProjectRead DTO.

        Raises:
            NotFoundError: If the project does not exist.
            ForbiddenError: If the actor lacks read access to the project.
        """
        actor = self.authz.require_actor()
        project = await self.repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_read(project_id)

        if touch_opened:
            project.last_opened_at = utc_now()
            await self.session.commit()
        return to_project_read(project, current_user_id=actor.user_id)

    async def update_project(
        self,
        project_id: uuid.UUID,
        payload: ProjectUpdate,
    ) -> ProjectRead:
        """Update Project fields, enforcing RBAC, strict shrink validation, and completion state.

        Args:
            project_id: Target Project UUID.
            payload: Partial Project update schema.

        Returns:
            Updated ProjectRead DTO.
        """
        actor = self.authz.require_actor()
        project = await self.repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)
        membership = await self.authz.require_write(project_id)

        if payload.is_archived is not None and membership.role == "agent":
            raise ForbiddenError(
                "Role 'agent' cannot archive or unarchive projects.",
                code="INSUFFICIENT_ROLE",
            )

        new_start = resolve_date_update(
            project.start_date, payload.start_date, payload.clear_start_date
        )
        new_end = resolve_date_update(
            project.end_date, payload.end_date, payload.clear_end_date
        )

        if new_start != project.start_date or new_end != project.end_date:
            validate_project_shrink(new_start, new_end, project.nodes, project.work_items)
            project.start_date = new_start
            project.end_date = new_end

        if payload.name is not None:
            project.name = payload.name.strip()
        if payload.description is not None:
            project.description = payload.description
        if payload.is_starred is not None:
            project.is_starred = payload.is_starred
        if payload.is_archived is not None:
            project.is_archived = payload.is_archived
        if payload.viewport_x is not None:
            project.viewport_x = payload.viewport_x
        if payload.viewport_y is not None:
            project.viewport_y = payload.viewport_y
        if payload.viewport_zoom is not None:
            project.viewport_zoom = payload.viewport_zoom

        if payload.status is not None and payload.status != project.status:
            project.status = payload.status
            project.completed_at = utc_now() if payload.status == "completed" else None

        await self.session.commit()
        loaded = await self.repo.get_project(project.id, with_children=True)
        recipients = await self.member_repo.list_project_member_user_ids(project_id)
        await event_broadcaster.publish(
            "project",
            "updated",
            str(project.id),
            str(project.id),
            recipient_user_ids=recipients,
        )
        return to_project_read(loaded or project, current_user_id=actor.user_id)

    async def delete_project(self, project_id: uuid.UUID) -> None:
        """Permanently delete a Project (owner-only; blocked over MCP).

        Args:
            project_id: Target Project UUID.
        """
        actor = self.authz.require_actor()
        if actor.is_mcp:
            raise ForbiddenError(
                "Permanent project deletion is not permitted over MCP.",
                code="MCP_DELETE_FORBIDDEN",
            )
        project = await self.repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_owner(project_id)

        recipients = await self.member_repo.list_project_member_user_ids(project_id)
        await self.session.delete(project)
        await self.session.commit()
        for uid in recipients:
            event_broadcaster.revoke_project_access(uid, str(project_id))
        await event_broadcaster.publish(
            "project",
            "deleted",
            str(project_id),
            str(project_id),
            recipient_user_ids=recipients,
        )
