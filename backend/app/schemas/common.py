"""Shared Pydantic base model and Literal type aliases for planX schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

ProjectStatus = Literal["active", "completed"]
NodeShape = Literal["rectangle", "pill", "diamond", "circle"]
NodeStatus = Literal["not_started", "in_progress", "completed"]
EdgeLineStyle = Literal["solid", "dashed"]
ColumnRole = Literal["backlog", "custom", "done"]
WorkItemPriority = Literal["low", "medium", "high", "urgent"]
RecurrenceStatus = Literal["active", "paused"]
CommentTargetType = Literal["whiteboard_node", "work_item", "calendar_day"]
CommentAuthorType = Literal["user", "ai_agent"]
ActorType = Literal["human", "agent"]
ProjectRole = Literal["owner", "editor", "viewer", "agent"]
McpScope = Literal["mcp:read", "mcp:write"]


class ORMModel(BaseModel):
    """Base Pydantic schema configured for SQLAlchemy ORM attributes."""

    model_config = ConfigDict(from_attributes=True)
