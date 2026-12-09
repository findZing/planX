"""REST API v1 endpoints for Project CRUD."""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from app.routers.deps import get_service
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.planx_service import PlanXService

router = APIRouter(tags=["projects"])


@router.get("/projects", response_model=List[ProjectRead])
async def list_projects(
    include_archived: bool = False,
    starred_only: bool = False,
    archived_only: bool = False,
    search: Optional[str] = None,
    sort_by: str = Query(default="last_opened", pattern="^(last_opened|updated|name)$"),
    service: PlanXService = Depends(get_service),
) -> List[ProjectRead]:
    """List projects with filtering, search, sorting, and mini-preview geometry.

    Args:
        include_archived: Include archived projects when listing all.
        starred_only: Return only starred projects.
        archived_only: Return only archived projects.
        search: Optional case-insensitive name search substring.
        sort_by: Sort mode ('last_opened', 'updated', 'name').
        service: Request-scoped PlanXService dependency.

    Returns:
        List of ProjectRead summaries.
    """
    return await service.list_projects(
        include_archived=include_archived,
        starred_only=starred_only,
        archived_only=archived_only,
        search=search,
        sort_by=sort_by,
    )


@router.post(
    "/projects",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    payload: ProjectCreate,
    service: PlanXService = Depends(get_service),
) -> ProjectRead:
    """Create a new Project.

    Args:
        payload: Project creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created ProjectRead DTO.
    """
    return await service.create_project(payload)


@router.get("/projects/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: uuid.UUID,
    touch: bool = False,
    service: PlanXService = Depends(get_service),
) -> ProjectRead:
    """Retrieve a single Project by ID.

    Args:
        project_id: Target Project UUID.
        touch: Whether to refresh last_opened_at timestamp.
        service: Request-scoped PlanXService dependency.

    Returns:
        ProjectRead DTO.
    """
    return await service.get_project(project_id, touch_opened=touch)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    service: PlanXService = Depends(get_service),
) -> ProjectRead:
    """Update Project metadata, strict timeline bounds, or completion status.

    Args:
        project_id: Target Project UUID.
        payload: Partial Project update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated ProjectRead DTO.
    """
    return await service.update_project(project_id, payload)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Permanently delete a Project.

    Args:
        project_id: Target Project UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_project(project_id)
