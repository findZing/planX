"""In-memory Server-Sent Events (SSE) broadcaster with per-user Project isolation."""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Optional, Set


@dataclass(eq=False)
class _SseSubscriber:
    """Active SSE browser connection scoped to a specific User and accessible projects."""

    user_id: uuid.UUID
    queue: asyncio.Queue[str]
    project_ids: Set[str] = field(default_factory=set)


class EventBroadcaster:
    """Pub/sub hub pushing domain mutation events only to authorized SSE browser clients."""

    def __init__(self) -> None:
        self._subscribers: Set[_SseSubscriber] = set()

    def grant_project_access(self, user_id: uuid.UUID, project_id: str) -> None:
        """Add a Project ID to all active SSE subscribers belonging to user_id.

        Args:
            user_id: Target User UUID.
            project_id: Project UUID string.
        """
        for sub in list(self._subscribers):
            if sub.user_id == user_id:
                sub.project_ids.add(project_id)

    def revoke_project_access(self, user_id: uuid.UUID, project_id: str) -> None:
        """Remove a Project ID from active SSE subscribers belonging to user_id.

        Args:
            user_id: Target User UUID.
            project_id: Project UUID string.
        """
        for sub in list(self._subscribers):
            if sub.user_id == user_id:
                sub.project_ids.discard(project_id)

    async def publish(
        self,
        entity: str,
        action: str,
        project_id: Optional[str] = None,
        entity_id: Optional[str] = None,
        recipient_user_ids: Optional[Iterable[uuid.UUID]] = None,
    ) -> None:
        """Broadcast a mutation event strictly to subscribers authorized for the Project.

        Args:
            entity: Mutated entity kind (e.g. 'project', 'node', 'work_item', 'comment').
            action: Mutation verb ('created', 'updated', 'deleted', 'layout', 'moved').
            project_id: Optional owning Project UUID string.
            entity_id: Optional mutated record UUID string.
            recipient_user_ids: Optional explicit set of authorized recipient User UUIDs.
        """
        payload: dict[str, Any] = {
            "entity": entity,
            "action": action,
            "project_id": project_id,
            "entity_id": entity_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        serialized = json.dumps(payload)
        allowed_users = set(recipient_user_ids) if recipient_user_ids is not None else None
        dead_subs: list[_SseSubscriber] = []

        for sub in list(self._subscribers):
            if allowed_users is not None:
                if sub.user_id not in allowed_users:
                    continue
            elif project_id is not None and project_id not in sub.project_ids:
                continue

            try:
                sub.queue.put_nowait(serialized)
            except asyncio.QueueFull:
                dead_subs.append(sub)

        for sub in dead_subs:
            self._subscribers.discard(sub)

    async def subscribe(
        self,
        user_id: uuid.UUID,
        initial_project_ids: Iterable[str],
    ) -> AsyncGenerator[str, None]:
        """Yield SSE-formatted event strings scoped to a specific authenticated user.

        Args:
            user_id: Authenticated User UUID opening the stream.
            initial_project_ids: Initial set of Project UUID strings the user can view.

        Yields:
            SSE frame strings (`data: {...}\\n\\n` or `: keepalive\\n\\n`).
        """
        sub = _SseSubscriber(
            user_id=user_id,
            queue=asyncio.Queue(maxsize=200),
            project_ids=set(initial_project_ids),
        )
        self._subscribers.add(sub)
        try:
            yield f"data: {json.dumps({'entity': 'system', 'action': 'connected'})}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(sub.queue.get(), timeout=25.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            self._subscribers.discard(sub)


event_broadcaster = EventBroadcaster()
