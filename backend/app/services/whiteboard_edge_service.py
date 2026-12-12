"""Domain service for WhiteboardEdge CRUD operations."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError, ValidationError
from app.models.entities import WhiteboardEdge
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.whiteboard import (
    WhiteboardEdgeCreate,
    WhiteboardEdgeRead,
    WhiteboardEdgeUpdate,
)
from app.services.authorization_service import AuthorizationService
from app.services.events import event_broadcaster


class WhiteboardEdgeService:
    """Business logic for connecting and managing WhiteboardEdges."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize WhiteboardEdgeService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.repo = WhiteboardRepository(session)

    async def create_edge(
        self,
        project_id: uuid.UUID,
        payload: WhiteboardEdgeCreate,
    ) -> WhiteboardEdgeRead:
        """Create a directed edge between two WhiteboardNodes in the same Project.

        Args:
            project_id: Owning Project UUID.
            payload: Edge creation payload.

        Returns:
            Serialized WhiteboardEdgeRead DTO.

        Raises:
            ValidationError: If source_node_id equals target_node_id.
            NotFoundError: If either endpoint node does not belong to the project.

        Side Effects:
            Commits a new edge row and broadcasts an 'edge:created' SSE event.
        """
        await self.authz.require_write(project_id)
        if payload.source_node_id == payload.target_node_id:
            raise ValidationError("Cannot connect a node to itself.")
        source = await self.repo.get_node(payload.source_node_id)
        target = await self.repo.get_node(payload.target_node_id)
        if source is None or source.project_id != project_id:
            raise NotFoundError("Source WhiteboardNode", payload.source_node_id)
        if target is None or target.project_id != project_id:
            raise NotFoundError("Target WhiteboardNode", payload.target_node_id)

        edge = WhiteboardEdge(
            project_id=project_id,
            source_node_id=payload.source_node_id,
            target_node_id=payload.target_node_id,
            source_handle=payload.source_handle,
            target_handle=payload.target_handle,
            label=payload.label,
            line_style=payload.line_style,
        )
        self.session.add(edge)
        await self.session.commit()
        await event_broadcaster.publish("edge", "created", str(project_id), str(edge.id))
        return WhiteboardEdgeRead.model_validate(edge)

    async def update_edge(
        self,
        edge_id: uuid.UUID,
        payload: WhiteboardEdgeUpdate,
    ) -> WhiteboardEdgeRead:
        """Update an edge's label or line style.

        Args:
            edge_id: Target WhiteboardEdge UUID.
            payload: Partial edge update payload.

        Returns:
            Updated WhiteboardEdgeRead DTO.

        Raises:
            NotFoundError: If the edge does not exist.

        Side Effects:
            Commits edge updates and broadcasts an 'edge:updated' SSE event.
        """
        edge = await self.repo.get_edge(edge_id)
        if edge is None:
            raise NotFoundError("WhiteboardEdge", edge_id)
        await self.authz.require_write(edge.project_id)
        if payload.label is not None:
            edge.label = payload.label
        if payload.line_style is not None:
            edge.line_style = payload.line_style
        await self.session.commit()
        await event_broadcaster.publish(
            "edge", "updated", str(edge.project_id), str(edge.id)
        )
        return WhiteboardEdgeRead.model_validate(edge)

    async def delete_edge(self, edge_id: uuid.UUID) -> None:
        """Delete a WhiteboardEdge.

        Args:
            edge_id: Target WhiteboardEdge UUID.

        Raises:
            NotFoundError: If the edge does not exist.

        Side Effects:
            Deletes the edge and broadcasts an 'edge:deleted' SSE event.
        """
        edge = await self.repo.get_edge(edge_id)
        if edge is None:
            raise NotFoundError("WhiteboardEdge", edge_id)
        await self.authz.require_write(edge.project_id)
        project_id = edge.project_id
        await self.session.delete(edge)
        await self.session.commit()
        await event_broadcaster.publish("edge", "deleted", str(project_id), str(edge_id))
