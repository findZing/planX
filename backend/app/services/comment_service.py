"""Domain service for polymorphic Comments on Nodes, WorkItems, and CalendarDays."""

from __future__ import annotations

import uuid
from datetime import date
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.entities import Comment
from app.repositories.comment_repo import CommentRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.comment import CommentCreate, CommentRead, CommentUpdate
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster
from app.services.serializers import to_comment_read


class CommentService:
    """Business logic for listing, creating, editing, and deleting Comments with RBAC."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize CommentService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.plan_repo = PlanRepository(session)
        self.comment_repo = CommentRepository(session)

    async def list_comments(
        self,
        project_id: uuid.UUID,
        target_type: str,
        target_id: Optional[uuid.UUID] = None,
        target_date: Optional[date] = None,
    ) -> List[CommentRead]:
        """List Markdown + Image comments for a node, work item, or calendar date.

        Args:
            project_id: Owning Project UUID.
            target_type: Target discriminator ('whiteboard_node', 'work_item', 'calendar_day').
            target_id: Target entity UUID (when target_type is node or work_item).
            target_date: Target date (when target_type is calendar_day).

        Returns:
            Chronologically ordered list of CommentRead DTOs with author summaries.
        """
        await self.authz.require_read(project_id)
        comments = await self.comment_repo.list_comments(
            project_id, target_type, target_id, target_date
        )
        return [to_comment_read(c) for c in comments]

    async def create_comment(
        self,
        project_id: uuid.UUID,
        payload: CommentCreate,
    ) -> CommentRead:
        """Create a Markdown + Image comment on a WhiteboardNode, WorkItem, or CalendarDay.

        Automatically records `author_id` from the authenticated actor and resolves
        `author_type` ('ai_agent' for MCP or agent bots, 'user' for human web actions).

        Args:
            project_id: Owning Project UUID.
            payload: Comment creation payload.

        Returns:
            Serialized CommentRead DTO.
        """
        actor = self.authz.require_actor()
        project = await self.project_repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_write(project_id)

        if payload.target_type == "calendar_day":
            if payload.target_date is None:
                raise ValidationError("target_date is required for calendar_day comments.")
        elif payload.target_type == "whiteboard_node":
            if payload.target_id is None:
                raise ValidationError(
                    "target_id is required for whiteboard_node comments."
                )
            node = await self.whiteboard_repo.get_node(payload.target_id)
            if node is None or node.project_id != project_id:
                raise NotFoundError("WhiteboardNode", payload.target_id)
        elif payload.target_type == "work_item":
            if payload.target_id is None:
                raise ValidationError("target_id is required for work_item comments.")
            item = await self.plan_repo.get_work_item(payload.target_id)
            if item is None or item.project_id != project_id:
                raise NotFoundError("WorkItem", payload.target_id)

        author_type = (
            "ai_agent"
            if actor.effective_comment_author_type == "ai_agent"
            else payload.author_type
        )
        comment = Comment(
            project_id=project_id,
            target_type=payload.target_type,
            target_id=payload.target_id,
            target_date=payload.target_date,
            author_type=author_type,
            author_id=actor.user_id,
            content=payload.content,
        )
        self.session.add(comment)
        await self.session.commit()
        loaded = await self.comment_repo.get_comment(comment.id)
        await event_broadcaster.publish(
            "comment", "created", str(project_id), str(comment.id)
        )
        return to_comment_read(loaded or comment)

    async def update_comment(
        self,
        comment_id: uuid.UUID,
        payload: CommentUpdate,
    ) -> CommentRead:
        """Edit an existing comment's Markdown content (author or project owner).

        Args:
            comment_id: Target Comment UUID.
            payload: Updated Markdown content payload.

        Returns:
            Updated CommentRead DTO.
        """
        actor = self.authz.require_actor()
        comment = await self.comment_repo.get_comment(comment_id)
        if comment is None:
            raise NotFoundError("Comment", comment_id)
        membership = await self.authz.require_write(comment.project_id)
        if (
            comment.author_id is not None
            and comment.author_id != actor.user_id
            and membership.role != "owner"
        ):
            raise ForbiddenError("Only the comment author or project owner can edit this comment.")

        comment.content = payload.content
        await self.session.commit()
        loaded = await self.comment_repo.get_comment(comment.id)
        await event_broadcaster.publish(
            "comment", "updated", str(comment.project_id), str(comment.id)
        )
        return to_comment_read(loaded or comment)

    async def delete_comment(self, comment_id: uuid.UUID) -> None:
        """Delete a comment (author or project owner).

        Args:
            comment_id: Target Comment UUID.
        """
        actor = self.authz.require_actor()
        comment = await self.comment_repo.get_comment(comment_id)
        if comment is None:
            raise NotFoundError("Comment", comment_id)
        membership = await self.authz.require_write(comment.project_id)
        if (
            comment.author_id is not None
            and comment.author_id != actor.user_id
            and membership.role != "owner"
        ):
            raise ForbiddenError(
                "Only the comment author or project owner can delete this comment."
            )

        project_id = comment.project_id
        await self.session.delete(comment)
        await self.session.commit()
        await event_broadcaster.publish(
            "comment", "deleted", str(project_id), str(comment_id)
        )
