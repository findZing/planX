"""Regression tests for refactored pure modules, REST routes, and MCP tool contracts."""

from __future__ import annotations

import uuid
from datetime import date
from types import SimpleNamespace

import pytest

from app.core.exceptions import ValidationError
from app.main import app
from app.mcp.parsing import parse_date, parse_required_date, parse_uuid
from app.mcp.server import mcp_server
from app.services.layout import compute_dag_layout
from app.services.timeline import resolve_date_update

EXPECTED_MCP_TOOLS = {
    "whoami",
    "list_project_members",
    "list_projects",
    "get_project_roadmap",
    "create_project",
    "update_project",
    "create_node",
    "update_node",
    "delete_node",
    "connect_nodes",
    "update_edge",
    "delete_edge",
    "create_note",
    "update_note",
    "delete_note",
    "auto_layout_whiteboard",
    "get_node_plan",
    "manage_plan_columns",
    "create_work_item",
    "update_work_item",
    "move_work_item",
    "delete_work_item",
    "manage_subtasks",
    "set_daily_recurrence",
    "log_daily_task_completion",
    "set_node_plan_completion",
    "list_calendar_items",
    "list_comments",
    "add_comment",
}


def test_resolve_date_update_semantics() -> None:
    """Verify clear flag, override value, and preserve-existing behavior."""
    existing = date(2026, 5, 1)
    override = date(2026, 5, 10)
    assert resolve_date_update(existing, override, clear_flag=True) is None
    assert resolve_date_update(existing, override, clear_flag=False) == override
    assert resolve_date_update(existing, None, clear_flag=False) == existing


def test_compute_dag_layout_lr_and_cycle_fallback() -> None:
    """Verify topological layering and deterministic fallback when edges form a cycle."""
    n1, n2, n3 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    nodes = [SimpleNamespace(id=n1), SimpleNamespace(id=n2), SimpleNamespace(id=n3)]
    edges = [
        SimpleNamespace(source_node_id=n1, target_node_id=n2),
        SimpleNamespace(source_node_id=n2, target_node_id=n3),
    ]

    lr = {p.node_id: p for p in compute_dag_layout(nodes, edges, direction="LR")}
    assert lr[n1].position_x < lr[n2].position_x < lr[n3].position_x

    tb = {p.node_id: p for p in compute_dag_layout(nodes, edges, direction="TB")}
    assert tb[n1].position_y < tb[n2].position_y < tb[n3].position_y

    cyclic_edges = [
        SimpleNamespace(source_node_id=n1, target_node_id=n2),
        SimpleNamespace(source_node_id=n2, target_node_id=n1),
    ]
    cyclic_positions = compute_dag_layout(nodes[:2], cyclic_edges, direction="LR")
    assert len(cyclic_positions) == 2


def test_mcp_parsing_validation_errors() -> None:
    """Verify MCP input parsers raise structured ValidationError on invalid values."""
    valid_id = uuid.uuid4()
    assert parse_uuid(str(valid_id), "project_id") == valid_id
    with pytest.raises(ValidationError):
        parse_uuid("not-a-uuid", "project_id")

    assert parse_date(None) is None
    assert parse_date("2026-06-15") == date(2026, 6, 15)
    with pytest.raises(ValidationError):
        parse_date("2026/06/15", "start_date")

    with pytest.raises(ValidationError):
        parse_required_date("", "log_date")


@pytest.mark.asyncio
async def test_mcp_server_registers_all_29_tools() -> None:
    """Ensure MCP tool modules register all 27 legacy tools plus whoami and list_project_members."""
    tools = await mcp_server.list_tools()
    registered = {tool.name for tool in tools}
    assert registered == EXPECTED_MCP_TOOLS


def test_api_router_registers_all_core_and_auth_endpoints() -> None:
    """Ensure all 40 core endpoints plus Auth, Google OAuth, Agents, Members, and MCP Token endpoints exist."""
    schema = app.openapi()
    route_keys = {
        (method.upper(), path)
        for path, operations in schema["paths"].items()
        if path.startswith("/api/v1/")
        for method in operations.keys()
        if method.lower() not in {"head", "options", "parameters"}
    }
    required_new = {
        ("GET", "/api/v1/auth/status"),
        ("POST", "/api/v1/auth/register"),
        ("POST", "/api/v1/auth/login"),
        ("POST", "/api/v1/auth/refresh"),
        ("POST", "/api/v1/auth/logout"),
        ("GET", "/api/v1/auth/me"),
        ("PATCH", "/api/v1/auth/me"),
        ("POST", "/api/v1/auth/change-password"),
        ("POST", "/api/v1/auth/set-password"),
        ("GET", "/api/v1/auth/google/login"),
        ("GET", "/api/v1/auth/google/callback"),
        ("DELETE", "/api/v1/auth/oauth/google"),
        ("GET", "/api/v1/users/search"),
        ("GET", "/api/v1/agents"),
        ("POST", "/api/v1/agents"),
        ("PATCH", "/api/v1/agents/{bot_id}"),
        ("DELETE", "/api/v1/agents/{bot_id}"),
        ("GET", "/api/v1/projects/{project_id}/members"),
        ("POST", "/api/v1/projects/{project_id}/members"),
        ("PATCH", "/api/v1/projects/{project_id}/members/{user_id}"),
        ("DELETE", "/api/v1/projects/{project_id}/members/{user_id}"),
        ("GET", "/api/v1/mcp-tokens"),
        ("POST", "/api/v1/mcp-tokens"),
        ("DELETE", "/api/v1/mcp-tokens/{token_id}"),
    }
    assert required_new.issubset(route_keys)
    assert len(route_keys) == 64
