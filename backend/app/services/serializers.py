"""Pure ORM-to-Pydantic serialization helpers for planX domain entities."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional

from app.models.entities import (
    Comment,
    KanbanColumn,
    Project,
    User,
    WhiteboardNode,
    WorkItem,
)
from app.schemas.auth import AuthUserRead, UserSummaryRead
from app.schemas.comment import CommentRead
from app.schemas.plan import (
    KanbanColumnRead,
    SubtaskRead,
    WorkItemDailyLogRead,
    WorkItemRead,
)
from app.schemas.project import MiniEdgePreview, MiniNodePreview, ProjectRead
from app.schemas.whiteboard import WhiteboardNodeRead


def to_user_summary(user: Optional[User]) -> Optional[UserSummaryRead]:
    """Convert an optional User ORM entity into a lightweight UserSummaryRead.

    Args:
        user: Optional SQLAlchemy User instance.

    Returns:
        Serialized UserSummaryRead or None.
    """
    if user is None:
        return None
    return UserSummaryRead(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        email=user.email,
        avatar_url=user.avatar_url,
        actor_type=user.actor_type,  # type: ignore[arg-type]
        is_active=user.is_active,
    )


def to_auth_user_read(user: User) -> AuthUserRead:
    """Convert a User ORM entity (with oauth_accounts loaded) into AuthUserRead.

    Args:
        user: SQLAlchemy User instance.

    Returns:
        Full authenticated profile DTO without leaking password_hash.
    """
    oauth_accounts = list(user.oauth_accounts) if "oauth_accounts" in user.__dict__ else []
    linked = sorted({acc.provider for acc in oauth_accounts})
    return AuthUserRead(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        email=user.email,
        avatar_url=user.avatar_url,
        actor_type=user.actor_type,  # type: ignore[arg-type]
        is_active=user.is_active,
        is_admin=user.is_admin,
        has_password=bool(user.password_hash),
        linked_providers=linked,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def to_comment_read(comment: Comment) -> CommentRead:
    """Convert a Comment ORM entity into CommentRead with optional author summary.

    Args:
        comment: SQLAlchemy Comment instance.

    Returns:
        Serialized CommentRead DTO.
    """
    author = comment.author if "author" in comment.__dict__ else None
    return CommentRead(
        id=comment.id,
        project_id=comment.project_id,
        target_type=comment.target_type,  # type: ignore[arg-type]
        target_id=comment.target_id,
        target_date=comment.target_date,
        author_type=comment.author_type,  # type: ignore[arg-type]
        author_id=comment.author_id,
        author=to_user_summary(author),
        content=comment.content,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
    )


def to_project_read(
    project: Project,
    include_previews: bool = True,
    current_user_id: Optional[uuid.UUID] = None,
) -> ProjectRead:
    """Convert a Project ORM entity into an enriched ProjectRead schema.

    Args:
        project: SQLAlchemy Project instance (optionally with preloaded relations).
        include_previews: Whether to include mini-preview node/edge coordinates.
        current_user_id: Optional acting User UUID to compute current_user_role.

    Returns:
        Serialized ProjectRead DTO with aggregated node/task progress and membership metadata.
    """
    nodes = list(project.nodes) if "nodes" in project.__dict__ else []
    edges = list(project.edges) if "edges" in project.__dict__ else []
    work_items = list(project.work_items) if "work_items" in project.__dict__ else []
    members = list(project.members) if "members" in project.__dict__ else []

    completed_nodes = sum(1 for n in nodes if n.status == "completed")
    completed_tasks = sum(
        1 for w in work_items if w.column is not None and w.column.system_role == "done"
    )
    current_role = None
    if current_user_id is not None:
        match = next((m for m in members if m.user_id == current_user_id), None)
        if match is not None:
            current_role = match.role

    preview_nodes = (
        [
            MiniNodePreview(
                id=n.id,
                position_x=n.position_x,
                position_y=n.position_y,
                shape=n.shape,
                status=n.status,
            )
            for n in nodes[:12]
        ]
        if include_previews
        else []
    )
    preview_edges = (
        [
            MiniEdgePreview(
                source_node_id=e.source_node_id,
                target_node_id=e.target_node_id,
            )
            for e in edges[:16]
        ]
        if include_previews
        else []
    )

    return ProjectRead(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,  # type: ignore[arg-type]
        start_date=project.start_date,
        end_date=project.end_date,
        completed_at=project.completed_at,
        is_starred=project.is_starred,
        is_archived=project.is_archived,
        viewport_x=project.viewport_x,
        viewport_y=project.viewport_y,
        viewport_zoom=project.viewport_zoom,
        last_opened_at=project.last_opened_at,
        created_at=project.created_at,
        updated_at=project.updated_at,
        total_nodes=len(nodes),
        completed_nodes=completed_nodes,
        total_tasks=len(work_items),
        completed_tasks=completed_tasks,
        preview_nodes=preview_nodes,
        preview_edges=preview_edges,
        current_user_role=current_role,  # type: ignore[arg-type]
        member_count=len(members),
    )


def to_node_read(node: WhiteboardNode, comment_count: int = 0) -> WhiteboardNodeRead:
    """Convert a WhiteboardNode ORM entity into an enriched WhiteboardNodeRead.

    Args:
        node: SQLAlchemy WhiteboardNode instance.
        comment_count: Number of comments attached to this node.

    Returns:
        Serialized WhiteboardNodeRead DTO with task progress counts.
    """
    items = list(node.work_items) if "work_items" in node.__dict__ else []
    done_tasks = sum(
        1 for w in items if w.column is not None and w.column.system_role == "done"
    )
    return WhiteboardNodeRead(
        id=node.id,
        project_id=node.project_id,
        title=node.title,
        description=node.description,
        start_date=node.start_date,
        end_date=node.end_date,
        shape=node.shape,  # type: ignore[arg-type]
        color=node.color,
        status=node.status,  # type: ignore[arg-type]
        is_plan_completed=node.is_plan_completed,
        position_x=node.position_x,
        position_y=node.position_y,
        width=node.width,
        height=node.height,
        sort_order=node.sort_order,
        total_tasks=len(items),
        done_tasks=done_tasks,
        comment_count=comment_count,
        created_at=node.created_at,
        updated_at=node.updated_at,
    )


def to_work_item_read(item: WorkItem, comment_count: int = 0) -> WorkItemRead:
    """Convert a WorkItem ORM entity into an enriched WorkItemRead.

    Args:
        item: SQLAlchemy WorkItem instance.
        comment_count: Number of comments attached to this work item.

    Returns:
        Serialized WorkItemRead DTO including subtasks, daily logs, assignee, and context labels.
    """
    subtasks = [
        SubtaskRead.model_validate(s)
        for s in (item.subtasks if "subtasks" in item.__dict__ else [])
    ]
    daily_logs = [
        WorkItemDailyLogRead.model_validate(log)
        for log in (item.daily_logs if "daily_logs" in item.__dict__ else [])
    ]
    node_title = item.node.title if "node" in item.__dict__ and item.node else None
    column_name = item.column.name if "column" in item.__dict__ and item.column else None
    column_role = (
        item.column.system_role if "column" in item.__dict__ and item.column else None
    )
    assignee = item.assignee if "assignee" in item.__dict__ else None
    created_by = item.created_by if "created_by" in item.__dict__ else None

    return WorkItemRead(
        id=item.id,
        project_id=item.project_id,
        node_id=item.node_id,
        column_id=item.column_id,
        title=item.title,
        description=item.description,
        priority=item.priority,  # type: ignore[arg-type]
        labels=list(item.labels or []),
        start_date=item.start_date,
        due_date=item.due_date,
        is_recurring_daily=item.is_recurring_daily,
        recurrence_status=item.recurrence_status,  # type: ignore[arg-type]
        recurrence_paused_at=item.recurrence_paused_at,
        position=item.position,
        completed_at=item.completed_at,
        created_at=item.created_at,
        updated_at=item.updated_at,
        subtasks=subtasks,
        daily_logs=daily_logs,
        comment_count=comment_count,
        node_title=node_title,
        column_name=column_name,
        column_role=column_role,
        assignee_id=item.assignee_id,
        created_by_id=item.created_by_id,
        assignee=to_user_summary(assignee),
        created_by=to_user_summary(created_by),
    )


def to_column_read(
    column: KanbanColumn,
    work_items: Optional[List[WorkItem]] = None,
    item_comment_counts: Optional[Dict[uuid.UUID, int]] = None,
) -> KanbanColumnRead:
    """Convert a KanbanColumn ORM entity into a KanbanColumnRead DTO.

    Args:
        column: SQLAlchemy KanbanColumn instance.
        work_items: Optional ordered list of WorkItems to embed in the column.
        item_comment_counts: Optional map of work_item_id -> comment count.

    Returns:
        Serialized KanbanColumnRead DTO.
    """
    counts = item_comment_counts or {}
    serialized_items = (
        [
            to_work_item_read(item, counts.get(item.id, 0))
            for item in sorted(work_items, key=lambda w: w.position)
        ]
        if work_items is not None
        else []
    )
    return KanbanColumnRead(
        id=column.id,
        node_id=column.node_id,
        name=column.name,
        system_role=column.system_role,  # type: ignore[arg-type]
        position=column.position,
        work_items=serialized_items,
    )
