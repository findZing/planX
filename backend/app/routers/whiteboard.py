"""REST API v1 endpoints for Whiteboard canvas, nodes, edges, notes, and auto-layout."""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, status

from app.routers.deps import get_service
from app.schemas.whiteboard import (
    AutoLayoutRequest,
    NodePositionsBatchUpdate,
    WhiteboardEdgeCreate,
    WhiteboardEdgeRead,
    WhiteboardEdgeUpdate,
    WhiteboardNodeCreate,
    WhiteboardNodeRead,
    WhiteboardNodeUpdate,
    WhiteboardNoteCreate,
    WhiteboardNoteRead,
    WhiteboardNoteUpdate,
    WhiteboardRead,
)
from app.services.planx_service import PlanXService

router = APIRouter(tags=["whiteboard"])


@router.get("/projects/{project_id}/whiteboard", response_model=WhiteboardRead)
async def get_whiteboard(
    project_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> WhiteboardRead:
    """Fetch complete Whiteboard canvas data for a Project.

    Args:
        project_id: Target Project UUID.
        service: Request-scoped PlanXService dependency.

    Returns:
        WhiteboardRead payload with project, nodes, edges, and notes.
    """
    return await service.get_whiteboard(project_id)


@router.post(
    "/projects/{project_id}/nodes",
    response_model=WhiteboardNodeRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_node(
    project_id: uuid.UUID,
    payload: WhiteboardNodeCreate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardNodeRead:
    """Create a WhiteboardNode with its 1-1 Kanban Plan (5 default columns).

    Args:
        project_id: Owning Project UUID.
        payload: Node creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created WhiteboardNodeRead DTO.
    """
    return await service.create_node(project_id, payload)


@router.patch("/nodes/{node_id}", response_model=WhiteboardNodeRead)
async def update_node(
    node_id: uuid.UUID,
    payload: WhiteboardNodeUpdate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardNodeRead:
    """Update a WhiteboardNode's properties, schedule, or position.

    Args:
        node_id: Target WhiteboardNode UUID.
        payload: Partial Node update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WhiteboardNodeRead DTO.
    """
    return await service.update_node(node_id, payload)


@router.patch(
    "/projects/{project_id}/whiteboard/positions",
    response_model=List[WhiteboardNodeRead],
)
async def batch_update_positions(
    project_id: uuid.UUID,
    payload: NodePositionsBatchUpdate,
    service: PlanXService = Depends(get_service),
) -> List[WhiteboardNodeRead]:
    """Batch save dragged WhiteboardNode positions.

    Args:
        project_id: Owning Project UUID.
        payload: List of updated node coordinates.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated list of WhiteboardNodeRead items.
    """
    return await service.batch_update_node_positions(project_id, payload)


@router.delete("/nodes/{node_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_node(
    node_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a WhiteboardNode and its 1-1 Kanban Plan.

    Args:
        node_id: Target WhiteboardNode UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_node(node_id)


@router.post(
    "/projects/{project_id}/whiteboard/auto-layout",
    response_model=List[WhiteboardNodeRead],
)
async def auto_layout_whiteboard(
    project_id: uuid.UUID,
    payload: AutoLayoutRequest,
    service: PlanXService = Depends(get_service),
) -> List[WhiteboardNodeRead]:
    """Arrange WhiteboardNodes using DAG topological layering.

    Args:
        project_id: Target Project UUID.
        payload: Layout direction request ('LR' or 'TB').
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated list of WhiteboardNodeRead items.
    """
    return await service.auto_layout_whiteboard(project_id, payload.direction)


@router.post(
    "/projects/{project_id}/edges",
    response_model=WhiteboardEdgeRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_edge(
    project_id: uuid.UUID,
    payload: WhiteboardEdgeCreate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardEdgeRead:
    """Create a directed dependency edge between two WhiteboardNodes.

    Args:
        project_id: Owning Project UUID.
        payload: Edge creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created WhiteboardEdgeRead DTO.
    """
    return await service.create_edge(project_id, payload)


@router.patch("/edges/{edge_id}", response_model=WhiteboardEdgeRead)
async def update_edge(
    edge_id: uuid.UUID,
    payload: WhiteboardEdgeUpdate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardEdgeRead:
    """Update a WhiteboardEdge's label or line style.

    Args:
        edge_id: Target WhiteboardEdge UUID.
        payload: Partial edge update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WhiteboardEdgeRead DTO.
    """
    return await service.update_edge(edge_id, payload)


@router.delete("/edges/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_edge(
    edge_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a WhiteboardEdge.

    Args:
        edge_id: Target WhiteboardEdge UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_edge(edge_id)


@router.post(
    "/projects/{project_id}/notes",
    response_model=WhiteboardNoteRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_note(
    project_id: uuid.UUID,
    payload: WhiteboardNoteCreate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardNoteRead:
    """Create a Markdown + Image sticky note on the Whiteboard.

    Args:
        project_id: Owning Project UUID.
        payload: Sticky note creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created WhiteboardNoteRead DTO.
    """
    return await service.create_note(project_id, payload)


@router.patch("/notes/{note_id}", response_model=WhiteboardNoteRead)
async def update_note(
    note_id: uuid.UUID,
    payload: WhiteboardNoteUpdate,
    service: PlanXService = Depends(get_service),
) -> WhiteboardNoteRead:
    """Update a sticky note.

    Args:
        note_id: Target WhiteboardNote UUID.
        payload: Partial sticky note update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WhiteboardNoteRead DTO.
    """
    return await service.update_note(note_id, payload)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a sticky note.

    Args:
        note_id: Target WhiteboardNote UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_note(note_id)
