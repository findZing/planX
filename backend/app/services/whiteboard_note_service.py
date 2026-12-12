"""Domain service for WhiteboardNote (sticky note) CRUD operations."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError
from app.models.entities import WhiteboardNote
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.whiteboard import (
    WhiteboardNoteCreate,
    WhiteboardNoteRead,
    WhiteboardNoteUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster


class WhiteboardNoteService:
    """Business logic for freeform Markdown + Image sticky notes on the Whiteboard."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize WhiteboardNoteService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.whiteboard_repo = WhiteboardRepository(session)

    async def create_note(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardNoteCreate,
    ) -> WhiteboardNoteRead:
        """Create a freeform Markdown + Image sticky note on the Whiteboard.

        Args:
            project_id: Owning Project UUID.
            payload: Sticky note creation payload.

        Returns:
            Serialized WhiteboardNoteRead DTO.

        Raises:
            NotFoundError: If the owning project does not exist.

        Side Effects:
            Commits the new note and broadcasts a 'note:created' SSE event.
        """
        project = await self.project_repo.get_project(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_write(project_id)
        note = WhiteboardNote(
            project_id=project_id,
            content=payload.content,
            color=payload.color,
            position_x=payload.position_x,
            position_y=payload.position_y,
            width=payload.width,
            height=payload.height,
        )
        self.session.add(note)
        await self.session.commit()
        await event_broadcaster.publish("note", "created", str(project_id), str(note.id))
        return WhiteboardNoteRead.model_validate(note)

    async def update_note(
        self,
        note_id: uuid.UUID,
        payload: WhiteboardNoteUpdate,
    ) -> WhiteboardNoteRead:
        """Update a sticky note's Markdown content, color, position, or dimensions.

        Args:
            note_id: Target WhiteboardNote UUID.
            payload: Partial note update payload.

        Returns:
            Updated WhiteboardNoteRead DTO.

        Raises:
            NotFoundError: If the sticky note does not exist.

        Side Effects:
            Commits note updates and broadcasts a 'note:updated' SSE event.
        """
        note = await self.whiteboard_repo.get_note(note_id)
        if note is None:
            raise NotFoundError("WhiteboardNote", note_id)
        await self.authz.require_write(note.project_id)
        if payload.content is not None:
            note.content = payload.content
        if payload.color is not None:
            note.color = payload.color
        if payload.position_x is not None:
            note.position_x = payload.position_x
        if payload.position_y is not None:
            note.position_y = payload.position_y
        if payload.width is not None:
            note.width = payload.width
        if payload.height is not None:
            note.height = payload.height
        await self.session.commit()
        await event_broadcaster.publish(
            "note", "updated", str(note.project_id), str(note.id)
        )
        return WhiteboardNoteRead.model_validate(note)

    async def delete_note(self, note_id: uuid.UUID) -> None:
        """Delete a WhiteboardNote.

        Args:
            note_id: Target WhiteboardNote UUID.

        Raises:
            NotFoundError: If the sticky note does not exist.

        Side Effects:
            Deletes the note and broadcasts a 'note:deleted' SSE event.
        """
        note = await self.whiteboard_repo.get_note(note_id)
        if note is None:
            raise NotFoundError("WhiteboardNote", note_id)
        await self.authz.require_write(note.project_id)
        project_id = note.project_id
        await self.session.delete(note)
        await self.session.commit()
        await event_broadcaster.publish("note", "deleted", str(project_id), str(note_id))
