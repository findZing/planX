"use client";

import React from "react";
import type { MiniEdgePreview, MiniNodePreview } from "@/types/planx";

interface ProjectMiniPreviewProps {
  nodes: MiniNodePreview[];
  edges: MiniEdgePreview[];
}

/**
 * Renders a normalized monochrome SVG thumbnail preview of a Project's Whiteboard flow.
 *
 * @param props.nodes Preview node coordinates and statuses.
 * @param props.edges Preview edge pairs.
 */
export function ProjectMiniPreview({ nodes, edges }: ProjectMiniPreviewProps) {
  if (nodes.length === 0) {
    return (
      <svg viewBox="0 0 280 120" className="w-full h-full">
        <rect
          x="96"
          y="40"
          width="88"
          height="40"
          rx="8"
          className="fill-white dark:fill-zinc-900 stroke-zinc-300 dark:stroke-zinc-700"
          strokeWidth="1.5"
          strokeDasharray="4 3"
        />
        <rect x="116" y="57" width="48" height="5" rx="2.5" className="fill-zinc-200 dark:fill-zinc-700" />
      </svg>
    );
  }

  const minX = Math.min(...nodes.map((n) => n.position_x));
  const maxX = Math.max(...nodes.map((n) => n.position_x)) + 220;
  const minY = Math.min(...nodes.map((n) => n.position_y));
  const maxY = Math.max(...nodes.map((n) => n.position_y)) + 100;
  const spanX = Math.max(maxX - minX, 300);
  const spanY = Math.max(maxY - minY, 160);

  const scale = Math.min(240 / spanX, 92 / spanY);
  const offsetX = 20 + (240 - spanX * scale) / 2;
  const offsetY = 14 + (92 - spanY * scale) / 2;

  const posMap = new Map<string, { x: number; y: number; w: number; h: number }>();
  for (const n of nodes) {
    const x = offsetX + (n.position_x - minX) * scale;
    const y = offsetY + (n.position_y - minY) * scale;
    const w = Math.max(42, 180 * scale);
    const h = Math.max(22, 74 * scale);
    posMap.set(n.id, { x, y, w, h });
  }

  return (
    <svg viewBox="0 0 280 120" className="w-full h-full">
      {edges.map((edge, idx) => {
        const s = posMap.get(edge.source_node_id);
        const t = posMap.get(edge.target_node_id);
        if (!s || !t) return null;
        return (
          <line
            key={`${edge.source_node_id}-${edge.target_node_id}-${idx}`}
            x1={s.x + s.w / 2}
            y1={s.y + s.h / 2}
            x2={t.x + t.w / 2}
            y2={t.y + t.h / 2}
            className="stroke-zinc-400 dark:stroke-zinc-600"
            strokeWidth="1.5"
          />
        );
      })}
      {nodes.map((node) => {
        const box = posMap.get(node.id);
        if (!box) return null;
        const isDone = node.status === "completed";
        const isActive = node.status === "in_progress";
        const rx = node.shape === "pill" ? box.h / 2 : 6;
        return (
          <g key={node.id}>
            <rect
              x={box.x}
              y={box.y}
              width={box.w}
              height={box.h}
              rx={rx}
              className={
                isDone
                  ? "fill-zinc-900 dark:fill-zinc-100"
                  : isActive
                    ? "fill-white dark:fill-zinc-900 stroke-zinc-900 dark:stroke-zinc-100"
                    : "fill-zinc-100 dark:fill-zinc-800 stroke-zinc-300 dark:stroke-zinc-700"
              }
              strokeWidth="1.5"
            />
            <rect
              x={box.x + 8}
              y={box.y + box.h / 2 - 2}
              width={Math.max(16, box.w - 20)}
              height={4}
              rx={2}
              className={
                isDone
                  ? "fill-white dark:fill-zinc-900"
                  : "fill-zinc-400 dark:fill-zinc-500"
              }
            />
          </g>
        );
      })}
    </svg>
  );
}
