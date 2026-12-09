"""MCP tools for Node Plan overview, Kanban column management, and completion toggle."""

from __future__ import annotations

from typing import Any, List, Literal, Optional

from mcp.server.fastmcp import FastMCP

from app.core.exceptions import ValidationError
from app.mcp.context import planx_service_context
from app.mcp.parsing import parse_uuid
from app.schemas.plan import (
    KanbanColumnCreate,
    KanbanColumnsReorder,
    KanbanColumnUpdate,
)


def register_plan_column_tools(mcp: FastMCP) -> None:
    """Register Node Plan and KanbanColumn MCP tools on the FastMCP server.

    Args:
        mcp: Target FastMCP server instance.
    """

    @mcp.tool()
    async def get_node_plan(node_id: str) -> dict[str, Any]:
        """Retrieve a Node's 1-1 Kanban Plan (columns, work items, subtasks, daily logs).

        Args:
            node_id: Target WhiteboardNode UUID.

        Returns:
            Serialized NodePlanRead structure.
        """
        async with planx_service_context("get_node_plan") as service:
            plan = await service.get_node_plan(parse_uuid(node_id, "node_id"))
            return plan.model_dump(mode="json")

    @mcp.tool()
    async def manage_plan_columns(
        node_id: str,
        action: Literal["create", "rename", "reorder", "delete"],
        name: Optional[str] = None,
        column_id: Optional[str] = None,
        target_column_id: Optional[str] = None,
        column_ids: Optional[List[str]] = None,
    ) -> dict[str, Any]:
        """Add, rename, reorder, or delete custom middle Kanban columns (Backlog/Done stay locked).

        Args:
            node_id: Owning WhiteboardNode UUID.
            action: Column operation ('create', 'rename', 'reorder', 'delete').
            name: Column name (for create/rename).
            column_id: Target column UUID (for rename/delete).
            target_column_id: Destination column UUID for task migration when deleting non-empty column.
            column_ids: Ordered list of custom column UUIDs (for reorder).

        Returns:
            Serialized column payload or deletion confirmation.

        Raises:
            ValidationError: If required parameters for the requested action are missing.
        """
        async with planx_service_context("manage_plan_columns") as service:
            if action == "create":
                col = await service.create_column(
                    parse_uuid(node_id, "node_id"),
                    KanbanColumnCreate(name=name or "Custom"),
                )
                return col.model_dump(mode="json")
            if action == "rename" and column_id and name:
                col = await service.update_column(
                    parse_uuid(column_id, "column_id"),
                    KanbanColumnUpdate(name=name),
                )
                return col.model_dump(mode="json")
            if action == "reorder" and column_ids:
                cols = await service.reorder_columns(
                    parse_uuid(node_id, "node_id"),
                    KanbanColumnsReorder(
                        column_ids=[parse_uuid(cid, "column_ids") for cid in column_ids]
                    ),
                )
                return {"columns": [c.model_dump(mode="json") for c in cols]}
            if action == "delete" and column_id:
                await service.delete_column(
                    parse_uuid(column_id, "column_id"),
                    target_column_id=(
                        parse_uuid(target_column_id, "target_column_id")
                        if target_column_id
                        else None
                    ),
                )
                return {"status": "deleted", "column_id": column_id}
            raise ValidationError("Invalid parameters for manage_plan_columns.")

    @mcp.tool()
    async def set_node_plan_completion(
        node_id: str,
        is_completed: bool,
        force: bool = True,
    ) -> dict[str, Any]:
        """Mark a Node's Plan completed or reopened and sync completion status to Whiteboard.

        Args:
            node_id: Target WhiteboardNode UUID.
            is_completed: Desired completion state.
            force: When False, reject if any WorkItems are not yet in Done.

        Returns:
            Serialized PlanCompletionResult with updated node and incomplete task count.
        """
        async with planx_service_context("set_node_plan_completion") as service:
            res = await service.set_node_plan_completion(
                parse_uuid(node_id, "node_id"), is_completed, force
            )
            return res.model_dump(mode="json")
