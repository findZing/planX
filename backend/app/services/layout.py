"""Pure DAG auto-layout algorithm (Kahn topological layering) for Whiteboard nodes."""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Dict, List, Sequence

from app.models.entities import WhiteboardEdge, WhiteboardNode


@dataclass(frozen=True)
class NodeLayoutPosition:
    """Computed canvas coordinates and sort order for a single WhiteboardNode."""

    node_id: uuid.UUID
    position_x: float
    position_y: float
    sort_order: int


def compute_dag_layout(
    nodes: Sequence[WhiteboardNode],
    edges: Sequence[WhiteboardEdge],
    direction: str = "LR",
) -> List[NodeLayoutPosition]:
    """Compute layered DAG coordinates using Kahn topological sorting.

    Args:
        nodes: Existing WhiteboardNode entities in the project.
        edges: Directed WhiteboardEdge entities connecting nodes.
        direction: Layout orientation, 'LR' (left-to-right) or 'TB' (top-to-bottom).

    Returns:
        List of NodeLayoutPosition entries with computed (x, y) and sort_order.
    """
    if not nodes:
        return []

    node_ids = [n.id for n in nodes]
    indegree: Dict[uuid.UUID, int] = {nid: 0 for nid in node_ids}
    adj: Dict[uuid.UUID, List[uuid.UUID]] = defaultdict(list)

    for edge in edges:
        if edge.source_node_id in indegree and edge.target_node_id in indegree:
            adj[edge.source_node_id].append(edge.target_node_id)
            indegree[edge.target_node_id] += 1

    level: Dict[uuid.UUID, int] = {nid: 0 for nid in node_ids}
    queue = deque([nid for nid, deg in indegree.items() if deg == 0])
    visited: set[uuid.UUID] = set()

    while queue:
        curr = queue.popleft()
        visited.add(curr)
        for nxt in adj[curr]:
            level[nxt] = max(level[nxt], level[curr] + 1)
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    # Fallback levels for nodes participating in cycles.
    max_lvl = max(level.values(), default=0)
    for nid in node_ids:
        if nid not in visited:
            max_lvl += 1
            level[nid] = max_lvl

    layers: Dict[int, List[uuid.UUID]] = defaultdict(list)
    for nid in node_ids:
        layers[level[nid]].append(nid)

    positions: List[NodeLayoutPosition] = []
    sort_idx = 0
    for lvl in sorted(layers.keys()):
        for row_idx, nid in enumerate(layers[lvl]):
            if direction == "TB":
                pos_x = 80.0 + row_idx * 300.0
                pos_y = 80.0 + lvl * 210.0
            else:
                pos_x = 80.0 + lvl * 330.0
                pos_y = 80.0 + row_idx * 195.0
            positions.append(
                NodeLayoutPosition(
                    node_id=nid,
                    position_x=pos_x,
                    position_y=pos_y,
                    sort_order=sort_idx,
                )
            )
            sort_idx += 1

    return positions
