"""In-memory Server-Sent Events (SSE) broadcaster for real-time UI sync."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any, Optional, Set


class EventBroadcaster:
    """Pub/sub hub pushing domain mutation events to connected SSE browser clients."""

    def __init__(self) -> None:
        self._subscribers: Set[asyncio.Queue[str]] = set()

    async def publish(
        self,
        entity: str,
        action: str,
        project_id: Optional[str] = None,
        entity_id: Optional[str] = None,
    ) -> None:
        """Broadcast a mutation event to all active SSE listeners.

        Args:
            entity: Mutated entity kind (e.g. 'project', 'node', 'work_item', 'comment').
            action: Mutation verb ('created', 'updated', 'deleted', 'layout', 'moved').
            project_id: Optional owning Project UUID string.
            entity_id: Optional mutated record UUID string.
        """
        payload: dict[str, Any] = {
            "entity": entity,
            "action": action,
            "project_id": project_id,
            "entity_id": entity_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        serialized = json.dumps(payload)
        dead_queues: list[asyncio.Queue[str]] = []
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(serialized)
            except asyncio.QueueFull:
                dead_queues.append(queue)
        for queue in dead_queues:
            self._subscribers.discard(queue)

    async def subscribe(self) -> AsyncGenerator[str, None]:
        """Yield SSE-formatted event strings with periodic keepalive comments.

        Yields:
            SSE frame strings (`data: {...}\\n\\n` or `: keepalive\\n\\n`).
        """
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=200)
        self._subscribers.add(queue)
        try:
            yield f"data: {json.dumps({'entity': 'system', 'action': 'connected'})}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=25.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            self._subscribers.discard(queue)


event_broadcaster = EventBroadcaster()
