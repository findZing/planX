"""Backward-compatible facade delegating to domain-specific planX services."""

from __future__ import annotations

import uuid
from datetime import date
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.models.entities import MediaAsset
from app.repositories.planx_repo import PlanXRepository
from app.schemas.calendar import CalendarRead
from app.schemas.comment import CommentCreate, CommentRead, CommentUpdate
from app.schemas.media import MediaAssetRead
from app.schemas.member import ProjectMemberRead
from app.schemas.plan import (
    DailyLogToggleRequest,
    KanbanColumnCreate,
    KanbanColumnRead,
    KanbanColumnsReorder,
    KanbanColumnUpdate,
    NodePlanRead,
    PlanCompletionResult,
    SubtaskCreate,
    SubtaskRead,
    SubtaskUpdate,
    WorkItemCreate,
    WorkItemMove,
    WorkItemRead,
    WorkItemUpdate,
)
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.schemas.whiteboard import (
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
from app.services.calendar_service import CalendarService
from app.services.column_service import ColumnService
from app.services.comment_service import CommentService
from app.services.media_service import (
    ALLOWED_IMAGE_TYPES,
    MediaService,
    ResolvedMediaFile,
)
from app.services.member_service import MemberService
from app.services.plan_service import PlanService
from app.services.project_service import ProjectService
from app.services.whiteboard_edge_service import WhiteboardEdgeService
from app.services.whiteboard_node_service import DEFAULT_COLUMNS, WhiteboardNodeService
from app.services.whiteboard_note_service import WhiteboardNoteService
from app.services.whiteboard_service import WhiteboardService
from app.services.work_item_service import WorkItemService

__all__ = ["ALLOWED_IMAGE_TYPES", "DEFAULT_COLUMNS", "PlanXService"]


class PlanXService:
    """Thin facade unifying all planX domain services over a shared AsyncSession."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize the facade and all underlying domain services with an actor context.

        Args:
            session: Active AsyncSession shared across all domain operations.
            actor: Authenticated AuthContext enforcing RBAC across REST and MCP.
        """
        self.session = session
        self.actor = actor
        self.repo = PlanXRepository(session)
        self.projects = ProjectService(session, actor)
        self.whiteboard = WhiteboardService(session, actor)
        self.nodes = WhiteboardNodeService(session, actor)
        self.edges = WhiteboardEdgeService(session, actor)
        self.notes = WhiteboardNoteService(session, actor)
        self.plans = PlanService(session, actor)
        self.columns = ColumnService(session, actor)
        self.work_items = WorkItemService(session, actor)
        self.calendar = CalendarService(session, actor)
        self.comments = CommentService(session, actor)
        self.media = MediaService(session, actor)

    async def list_project_members(self, project_id: uuid.UUID) -> List[ProjectMemberRead]:
        """List human and AI Agent members of a Project."""
        if self.actor is None:
            from app.core.exceptions import UnauthorizedError

            raise UnauthorizedError("Authentication required.")
        return await MemberService(self.session, self.actor).list_members(project_id)

    # Projects
    async def list_projects(
        self,
        include_archived: bool = False,
        starred_only: bool = False,
        archived_only: bool = False,
        search: Optional[str] = None,
        sort_by: str = "last_opened",
    ) -> List[ProjectRead]:
        """Delegate to ProjectService.list_projects."""
        return await self.projects.list_projects(
            include_archived=include_archived,
            starred_only=starred_only,
            archived_only=archived_only,
            search=search,
            sort_by=sort_by,
        )

    async def create_project(self, payload: ProjectCreate) -> ProjectRead:
        """Delegate to ProjectService.create_project."""
        return await self.projects.create_project(payload)

    async def get_project(
        self,
        project_id: uuid.UUID,
        touch_opened: bool = False,
    ) -> ProjectRead:
        """Delegate to ProjectService.get_project."""
        return await self.projects.get_project(project_id, touch_opened=touch_opened)

    async def update_project(
        self,
        project_id: uuid.UUID,
        payload: ProjectUpdate,
    ) -> ProjectRead:
        """Delegate to ProjectService.update_project."""
        return await self.projects.update_project(project_id, payload)

    async def delete_project(self, project_id: uuid.UUID) -> None:
        """Delegate to ProjectService.delete_project."""
        await self.projects.delete_project(project_id)

    # Whiteboard
    async def get_whiteboard(self, project_id: uuid.UUID) -> WhiteboardRead:
        """Delegate to WhiteboardService.get_whiteboard."""
        return await self.whiteboard.get_whiteboard(project_id)

    async def batch_update_node_positions(
        self,
        project_id: uuid.UUID,
        payload: NodePositionsBatchUpdate,
    ) -> List[WhiteboardNodeRead]:
        """Delegate to WhiteboardService.batch_update_node_positions."""
        return await self.whiteboard.batch_update_node_positions(project_id, payload)

    async def auto_layout_whiteboard(
        self,
        project_id: uuid.UUID,
        direction: str = "LR",
    ) -> List[WhiteboardNodeRead]:
        """Delegate to WhiteboardService.auto_layout_whiteboard."""
        return await self.whiteboard.auto_layout_whiteboard(project_id, direction=direction)

    async def create_node(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardNodeCreate,
    ) -> WhiteboardNodeRead:
        """Delegate to WhiteboardNodeService.create_node."""
        return await self.nodes.create_node(project_id, payload)

    async def update_node(
        self,
        node_id: uuid.UUID,
        payload: WhiteboardNodeUpdate,
    ) -> WhiteboardNodeRead:
        """Delegate to WhiteboardNodeService.update_node."""
        return await self.nodes.update_node(node_id, payload)

    async def delete_node(self, node_id: uuid.UUID) -> None:
        """Delegate to WhiteboardNodeService.delete_node."""
        await self.nodes.delete_node(node_id)

    async def create_edge(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardEdgeCreate,
    ) -> WhiteboardEdgeRead:
        """Delegate to WhiteboardEdgeService.create_edge."""
        return await self.edges.create_edge(project_id, payload)

    async def update_edge(
        self,
        edge_id: uuid.UUID,
        payload: WhiteboardEdgeUpdate,
    ) -> WhiteboardEdgeRead:
        """Delegate to WhiteboardEdgeService.update_edge."""
        return await self.edges.update_edge(edge_id, payload)

    async def delete_edge(self, edge_id: uuid.UUID) -> None:
        """Delegate to WhiteboardEdgeService.delete_edge."""
        await self.edges.delete_edge(edge_id)

    async def create_note(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardNoteCreate,
    ) -> WhiteboardNoteRead:
        """Delegate to WhiteboardNoteService.create_note."""
        return await self.notes.create_note(project_id, payload)

    async def update_note(
        self,
        note_id: uuid.UUID,
        payload: WhiteboardNoteUpdate,
    ) -> WhiteboardNoteRead:
        """Delegate to WhiteboardNoteService.update_note."""
        return await self.notes.update_note(note_id, payload)

    async def delete_note(self, note_id: uuid.UUID) -> None:
        """Delegate to WhiteboardNoteService.delete_note."""
        await self.notes.delete_note(note_id)

    # Plan & Columns
    async def get_node_plan(self, node_id: uuid.UUID) -> NodePlanRead:
        """Delegate to PlanService.get_node_plan."""
        return await self.plans.get_node_plan(node_id)

    async def set_node_plan_completion(
        self,
        node_id: uuid.UUID,
        is_completed: bool,
        force: bool = True,
    ) -> PlanCompletionResult:
        """Delegate to PlanService.set_node_plan_completion."""
        return await self.plans.set_node_plan_completion(
            node_id, is_completed=is_completed, force=force
        )

    async def create_column(
        self,
        node_id: uuid.UUID,
        payload: KanbanColumnCreate,
    ) -> KanbanColumnRead:
        """Delegate to ColumnService.create_column."""
        return await self.columns.create_column(node_id, payload)

    async def update_column(
        self,
        column_id: uuid.UUID,
        payload: KanbanColumnUpdate,
    ) -> KanbanColumnRead:
        """Delegate to ColumnService.update_column."""
        return await self.columns.update_column(column_id, payload)

    async def reorder_columns(
        self,
        node_id: uuid.UUID,
        payload: KanbanColumnsReorder,
    ) -> List[KanbanColumnRead]:
        """Delegate to ColumnService.reorder_columns."""
        return await self.columns.reorder_columns(node_id, payload)

    async def delete_column(
        self,
        column_id: uuid.UUID,
        target_column_id: Optional[uuid.UUID] = None,
    ) -> None:
        """Delegate to ColumnService.delete_column."""
        await self.columns.delete_column(column_id, target_column_id=target_column_id)

    # WorkItems, Subtasks & Daily Logs
    async def create_work_item(
        self,
        node_id: uuid.UUID,
        payload: WorkItemCreate,
    ) -> WorkItemRead:
        """Delegate to WorkItemService.create_work_item."""
        return await self.work_items.create_work_item(node_id, payload)

    async def update_work_item(
        self,
        work_item_id: uuid.UUID,
        payload: WorkItemUpdate,
    ) -> WorkItemRead:
        """Delegate to WorkItemService.update_work_item."""
        return await self.work_items.update_work_item(work_item_id, payload)

    async def move_work_item(
        self,
        work_item_id: uuid.UUID,
        payload: WorkItemMove,
    ) -> WorkItemRead:
        """Delegate to WorkItemService.move_work_item."""
        return await self.work_items.move_work_item(work_item_id, payload)

    async def delete_work_item(self, work_item_id: uuid.UUID) -> None:
        """Delegate to WorkItemService.delete_work_item."""
        await self.work_items.delete_work_item(work_item_id)

    async def toggle_daily_log(
        self,
        work_item_id: uuid.UUID,
        payload: DailyLogToggleRequest,
    ) -> WorkItemRead:
        """Delegate to WorkItemService.toggle_daily_log."""
        return await self.work_items.toggle_daily_log(work_item_id, payload)

    async def create_subtask(
        self,
        work_item_id: uuid.UUID,
        payload: SubtaskCreate,
    ) -> SubtaskRead:
        """Delegate to WorkItemService.create_subtask."""
        return await self.work_items.create_subtask(work_item_id, payload)

    async def update_subtask(
        self,
        subtask_id: uuid.UUID,
        payload: SubtaskUpdate,
    ) -> SubtaskRead:
        """Delegate to WorkItemService.update_subtask."""
        return await self.work_items.update_subtask(subtask_id, payload)

    async def delete_subtask(self, subtask_id: uuid.UUID) -> None:
        """Delegate to WorkItemService.delete_subtask."""
        await self.work_items.delete_subtask(subtask_id)

    # Calendar
    async def get_calendar(
        self,
        project_id: uuid.UUID,
        start_date: date,
        end_date: date,
    ) -> CalendarRead:
        """Delegate to CalendarService.get_calendar."""
        return await self.calendar.get_calendar(project_id, start_date, end_date)

    # Comments
    async def list_comments(
        self,
        project_id: uuid.UUID,
        target_type: str,
        target_id: Optional[uuid.UUID] = None,
        target_date: Optional[date] = None,
    ) -> List[CommentRead]:
        """Delegate to CommentService.list_comments."""
        return await self.comments.list_comments(
            project_id, target_type, target_id=target_id, target_date=target_date
        )

    async def create_comment(
        self,
        project_id: uuid.UUID,
        payload: CommentCreate,
    ) -> CommentRead:
        """Delegate to CommentService.create_comment."""
        return await self.comments.create_comment(project_id, payload)

    async def update_comment(
        self,
        comment_id: uuid.UUID,
        payload: CommentUpdate,
    ) -> CommentRead:
        """Delegate to CommentService.update_comment."""
        return await self.comments.update_comment(comment_id, payload)

    async def delete_comment(self, comment_id: uuid.UUID) -> None:
        """Delegate to CommentService.delete_comment."""
        await self.comments.delete_comment(comment_id)

    # Media
    async def save_image_upload(
        self,
        project_id: uuid.UUID,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> MediaAssetRead:
        """Delegate to MediaService.save_image_upload."""
        return await self.media.save_image_upload(
            project_id, filename, content_type, data
        )

    async def get_media_asset(self, asset_id: uuid.UUID) -> MediaAsset:
        """Delegate to MediaService.get_media_asset."""
        return await self.media.get_media_asset(asset_id)

    async def resolve_media_file(self, asset_id: uuid.UUID) -> ResolvedMediaFile:
        """Delegate to MediaService.resolve_media_file."""
        return await self.media.resolve_media_file(asset_id)
