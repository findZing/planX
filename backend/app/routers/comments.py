"""REST API v1 endpoints for polymorphic Comments."""

from __future__ import annotations

import uuid
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from app.routers.deps import get_service
from app.schemas.comment import CommentCreate, CommentRead, CommentUpdate
from app.services.planx_service import PlanXService

router = APIRouter(tags=["comments"])


@router.get("/projects/{project_id}/comments", response_model=List[CommentRead])
async def list_comments(
    project_id: uuid.UUID,
    target_type: str = Query(..., pattern="^(whiteboard_node|work_item|calendar_day)$"),
    target_id: Optional[uuid.UUID] = None,
    target_date: Optional[date] = None,
    service: PlanXService = Depends(get_service),
) -> List[CommentRead]:
    """List comments for a WhiteboardNode, WorkItem, or CalendarDay.

    Args:
        project_id: Owning Project UUID.
        target_type: Comment target discriminator.
        target_id: Target entity UUID (for node or work_item).
        target_date: Target calendar date (for calendar_day).
        service: Request-scoped PlanXService dependency.

    Returns:
        Chronological list of CommentRead DTOs.
    """
    return await service.list_comments(project_id, target_type, target_id, target_date)


@router.post(
    "/projects/{project_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    project_id: uuid.UUID,
    payload: CommentCreate,
    service: PlanXService = Depends(get_service),
) -> CommentRead:
    """Create a Markdown + Image comment.

    Args:
        project_id: Owning Project UUID.
        payload: Comment creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created CommentRead DTO.
    """
    return await service.create_comment(project_id, payload)


@router.patch("/comments/{comment_id}", response_model=CommentRead)
async def update_comment(
    comment_id: uuid.UUID,
    payload: CommentUpdate,
    service: PlanXService = Depends(get_service),
) -> CommentRead:
    """Update a comment's Markdown content.

    Args:
        comment_id: Target Comment UUID.
        payload: Comment update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated CommentRead DTO.
    """
    return await service.update_comment(comment_id, payload)


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a comment.

    Args:
        comment_id: Target Comment UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_comment(comment_id)
