"""Domain service for Project CRUD, filtering, and lifecycle updates."""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.entities import Project, utc_now
from app.repositories.project_repo import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.events import event_broadcaster
from app.services.serializers import to_project_read
from app.services.timeline import (
    resolve_date_update,
    validate_date_order,
    validate_project_shrink,
)


class ProjectService:
    """Business logic for managing planX Projects."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize ProjectService with an async database session.

        Args:
            session: Active AsyncSession for database transactions.
        """
        self.session = session
        self.repo = ProjectRepository(session)

    async def list_projects(
        self,
        include_archived: bool = False,
        starred_only: bool = False,
        archived_only: bool = False,
        search: Optional[str] = None,
        sort_by: str = "last_opened",
    ) -> List[ProjectRead]:
        """List projects matching optional filter and sort parameters.

        Args:
            include_archived: Include archived projects when listing all.
            starred_only: Return only starred projects.
            archived_only: Return only archived projects.
            search: Optional case-insensitive search substring.
            sort_by: Sort mode ('last_opened', 'updated', 'name').

        Returns:
            Serialized list of ProjectRead summaries.
        """
        projects = await self.repo.list_projects(
            include_archived=include_archived,
            starred_only=starred_only,
            archived_only=archived_only,
            search=search,
            sort_by=sort_by,
        )
        return [to_project_read(p) for p in projects]

    async def create_project(self, payload: ProjectCreate) -> ProjectRead:
        """Create a new Project after validating its date order.

        Args:
            payload: Project creation schema.

        Returns:
            Serialized ProjectRead DTO.

        Side Effects:
            Commits a new Project row and broadcasts a 'project:created' SSE event.
        """
        validate_date_order(payload.start_date, payload.end_date, "Project")
        project = Project(
            name=payload.name.strip(),
            description=payload.description,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
        self.session.add(project)
        await self.session.commit()
        loaded = await self.repo.get_project(project.id, with_children=True)
        await event_broadcaster.publish("project", "created", str(project.id), str(project.id))
        return to_project_read(loaded or project)

    async def get_project(
        self,
        project_id: uuid.UUID,
        touch_opened: bool = False,
    ) -> ProjectRead:
        """Retrieve a single Project and optionally refresh last_opened_at.

        Args:
            project_id: Target Project UUID.
            touch_opened: Whether to update last_opened_at timestamp.

        Returns:
            Serialized ProjectRead DTO.

        Raises:
            NotFoundError: If the project does not exist.
        """
        project = await self.repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)
        if touch_opened:
            project.last_opened_at = utc_now()
            await self.session.commit()
        return to_project_read(project)

    async def update_project(
        self,
        project_id: uuid.UUID,
        payload: ProjectUpdate,
    ) -> ProjectRead:
        """Update Project fields, enforcing strict shrink validation and completion state.

        Args:
            project_id: Target Project UUID.
            payload: Partial Project update schema.

        Returns:
            Updated ProjectRead DTO.

        Raises:
            NotFoundError: If the project does not exist.
            TimelineViolationError: If new bounds exclude existing child items.

        Side Effects:
            Commits project changes and broadcasts a 'project:updated' SSE event.
        """
        project = await self.repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)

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
        await event_broadcaster.publish("project", "updated", str(project.id), str(project.id))
        return to_project_read(loaded or project)

    async def delete_project(self, project_id: uuid.UUID) -> None:
        """Permanently delete a Project and all nested entities.

        Args:
            project_id: Target Project UUID.

        Raises:
            NotFoundError: If the project does not exist.

        Side Effects:
            Deletes the project and broadcasts a 'project:deleted' SSE event.
        """
        project = await self.repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.session.delete(project)
        await self.session.commit()
        await event_broadcaster.publish("project", "deleted", str(project_id), str(project_id))
