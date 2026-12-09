"""REST API v1 endpoints for Node Kanban Plan, Columns, WorkItems, Subtasks, and Daily Logs."""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, status

from app.routers.deps import get_service
from app.schemas.plan import (
    DailyLogToggleRequest,
    KanbanColumnCreate,
    KanbanColumnRead,
    KanbanColumnsReorder,
    KanbanColumnUpdate,
    NodePlanRead,
    PlanCompletionRequest,
    PlanCompletionResult,
    SubtaskCreate,
    SubtaskRead,
    SubtaskUpdate,
    WorkItemCreate,
    WorkItemMove,
    WorkItemRead,
    WorkItemUpdate,
)
from app.services.planx_service import PlanXService

router = APIRouter(tags=["plan"])


@router.get("/nodes/{node_id}/plan", response_model=NodePlanRead)
async def get_node_plan(
    node_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> NodePlanRead:
    """Fetch a WhiteboardNode's 1-1 Kanban Plan.

    Args:
        node_id: Target WhiteboardNode UUID.
        service: Request-scoped PlanXService dependency.

    Returns:
        Complete NodePlanRead payload.
    """
    return await service.get_node_plan(node_id)


@router.post("/nodes/{node_id}/completion", response_model=PlanCompletionResult)
async def set_node_completion(
    node_id: uuid.UUID,
    payload: PlanCompletionRequest,
    service: PlanXService = Depends(get_service),
) -> PlanCompletionResult:
    """Confirm or reopen completion of a Node's Plan and sync to Whiteboard.

    Args:
        node_id: Target WhiteboardNode UUID.
        payload: Completion flag and optional force override.
        service: Request-scoped PlanXService dependency.

    Returns:
        PlanCompletionResult with updated node and incomplete task count.
    """
    return await service.set_node_plan_completion(
        node_id, payload.is_completed, payload.force
    )


@router.post(
    "/nodes/{node_id}/columns",
    response_model=KanbanColumnRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_column(
    node_id: uuid.UUID,
    payload: KanbanColumnCreate,
    service: PlanXService = Depends(get_service),
) -> KanbanColumnRead:
    """Add a custom column between Backlog and Done.

    Args:
        node_id: Owning WhiteboardNode UUID.
        payload: Column creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created KanbanColumnRead DTO.
    """
    return await service.create_column(node_id, payload)


@router.patch("/columns/{column_id}", response_model=KanbanColumnRead)
async def update_column(
    column_id: uuid.UUID,
    payload: KanbanColumnUpdate,
    service: PlanXService = Depends(get_service),
) -> KanbanColumnRead:
    """Rename a Kanban column.

    Args:
        column_id: Target KanbanColumn UUID.
        payload: Rename body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated KanbanColumnRead DTO.
    """
    return await service.update_column(column_id, payload)


@router.post("/nodes/{node_id}/columns/reorder", response_model=List[KanbanColumnRead])
async def reorder_columns(
    node_id: uuid.UUID,
    payload: KanbanColumnsReorder,
    service: PlanXService = Depends(get_service),
) -> List[KanbanColumnRead]:
    """Reorder custom middle columns while preserving Backlog first and Done last.

    Args:
        node_id: Owning WhiteboardNode UUID.
        payload: Ordered list of custom column UUIDs.
        service: Request-scoped PlanXService dependency.

    Returns:
        Ordered list of KanbanColumnRead DTOs.
    """
    return await service.reorder_columns(node_id, payload)


@router.delete("/columns/{column_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_column(
    column_id: uuid.UUID,
    target_column_id: Optional[uuid.UUID] = None,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a custom middle column, migrating any existing WorkItems to target_column_id.

    Args:
        column_id: Target KanbanColumn UUID.
        target_column_id: Optional destination column UUID for migrating tasks.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_column(column_id, target_column_id=target_column_id)


@router.post(
    "/nodes/{node_id}/work-items",
    response_model=WorkItemRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_work_item(
    node_id: uuid.UUID,
    payload: WorkItemCreate,
    service: PlanXService = Depends(get_service),
) -> WorkItemRead:
    """Create a WorkItem inside a Node's Kanban Plan.

    Args:
        node_id: Owning WhiteboardNode UUID.
        payload: WorkItem creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created WorkItemRead DTO.
    """
    return await service.create_work_item(node_id, payload)


@router.patch("/work-items/{work_item_id}", response_model=WorkItemRead)
async def update_work_item(
    work_item_id: uuid.UUID,
    payload: WorkItemUpdate,
    service: PlanXService = Depends(get_service),
) -> WorkItemRead:
    """Update a WorkItem's details, schedule, or daily recurrence status.

    Args:
        work_item_id: Target WorkItem UUID.
        payload: Partial WorkItem update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WorkItemRead DTO.
    """
    return await service.update_work_item(work_item_id, payload)


@router.post("/work-items/{work_item_id}/move", response_model=WorkItemRead)
async def move_work_item(
    work_item_id: uuid.UUID,
    payload: WorkItemMove,
    service: PlanXService = Depends(get_service),
) -> WorkItemRead:
    """Move a WorkItem across columns or reorder within a column.

    Args:
        work_item_id: Target WorkItem UUID.
        payload: Target column UUID and position index.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WorkItemRead DTO.
    """
    return await service.move_work_item(work_item_id, payload)


@router.post("/work-items/{work_item_id}/daily-logs", response_model=WorkItemRead)
async def toggle_daily_log(
    work_item_id: uuid.UUID,
    payload: DailyLogToggleRequest,
    service: PlanXService = Depends(get_service),
) -> WorkItemRead:
    """Toggle per-day completion state for a Daily Recurring WorkItem.

    Args:
        work_item_id: Target recurring WorkItem UUID.
        payload: Date and completion state body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated WorkItemRead DTO.
    """
    return await service.toggle_daily_log(work_item_id, payload)


@router.delete("/work-items/{work_item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_work_item(
    work_item_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a WorkItem.

    Args:
        work_item_id: Target WorkItem UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_work_item(work_item_id)


@router.post(
    "/work-items/{work_item_id}/subtasks",
    response_model=SubtaskRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_subtask(
    work_item_id: uuid.UUID,
    payload: SubtaskCreate,
    service: PlanXService = Depends(get_service),
) -> SubtaskRead:
    """Add a subtask under a WorkItem.

    Args:
        work_item_id: Parent WorkItem UUID.
        payload: Subtask creation body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Created SubtaskRead DTO.
    """
    return await service.create_subtask(work_item_id, payload)


@router.patch("/subtasks/{subtask_id}", response_model=SubtaskRead)
async def update_subtask(
    subtask_id: uuid.UUID,
    payload: SubtaskUpdate,
    service: PlanXService = Depends(get_service),
) -> SubtaskRead:
    """Update a subtask.

    Args:
        subtask_id: Target Subtask UUID.
        payload: Partial subtask update body.
        service: Request-scoped PlanXService dependency.

    Returns:
        Updated SubtaskRead DTO.
    """
    return await service.update_subtask(subtask_id, payload)


@router.delete("/subtasks/{subtask_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subtask(
    subtask_id: uuid.UUID,
    service: PlanXService = Depends(get_service),
) -> None:
    """Delete a subtask.

    Args:
        subtask_id: Target Subtask UUID.
        service: Request-scoped PlanXService dependency.
    """
    await service.delete_subtask(subtask_id)
