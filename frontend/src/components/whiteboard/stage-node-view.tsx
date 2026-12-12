"use client";

import React from "react";
import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import { ArrowRight, Calendar, MessageSquare } from "lucide-react";
import { ACCENT_COLORS } from "@/components/whiteboard/whiteboard-constants";
import { formatDateRange } from "@/lib/date-utils";
import type { WhiteboardNode } from "@/types/planx";

export type StageNodeData = {
  node: WhiteboardNode;
  onOpenPlan: (nodeId: string) => void;
};

/**
 * Custom React Flow node rendering a roadmap stage with status pill, progress bar, and Plan shortcut.
 *
 * @param props React Flow node props containing the WhiteboardNode and navigation callback.
 */
export const StageNodeView = React.memo(function StageNodeView({
  data,
  selected,
}: NodeProps<Node<StageNodeData>>) {
  const { node, onOpenPlan } = data;
  const accent = ACCENT_COLORS[node.color] || ACCENT_COLORS.monochrome;
  const pct =
    node.total_tasks > 0 ? Math.round((node.done_tasks / node.total_tasks) * 100) : 0;

  const shapeClass =
    node.shape === "pill"
      ? "rounded-full px-5 py-3.5"
      : node.shape === "circle"
        ? "rounded-full w-48 h-48 justify-center text-center p-5"
        : node.shape === "diamond"
          ? "rounded-2xl border-dashed p-3.5"
          : "rounded-xl p-3.5";

  return (
    <div
      onDoubleClick={() => onOpenPlan(node.id)}
      className={`min-w-[228px] max-w-[264px] bg-white dark:bg-zinc-900 border-2 transition-shadow flex flex-col gap-2 ${shapeClass} ${
        selected
          ? "border-zinc-950 dark:border-zinc-50 shadow-lg"
          : node.status === "completed"
            ? "border-emerald-600 shadow-sm"
            : `${accent.border} shadow-sm`
      }`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-2.5 !h-2.5 !bg-zinc-900 dark:!bg-zinc-100"
      />
      <Handle
        type="source"
        position={Position.Right}
        className="!w-2.5 !h-2.5 !bg-zinc-900 dark:!bg-zinc-100"
      />

      <div className="flex items-center justify-between gap-2 text-[10px]">
        <span
          className={`px-2 py-0.5 rounded-full font-bold uppercase tracking-wide ${
            node.status === "completed"
              ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
              : node.status === "in_progress"
                ? accent.badge
                : "bg-zinc-100 text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
          }`}
        >
          {node.status === "completed"
            ? "✓ Done"
            : node.status === "in_progress"
              ? "● In Progress"
              : "○ Not Started"}
        </span>

        <div className="flex items-center gap-2 font-semibold text-zinc-600 dark:text-zinc-400">
          <span>
            {node.done_tasks}/{node.total_tasks}
          </span>
          {node.comment_count > 0 && (
            <span className="flex items-center gap-0.5 text-zinc-900 dark:text-zinc-100">
              <MessageSquare className="w-3 h-3" />
              {node.comment_count}
            </span>
          )}
        </div>
      </div>

      <div className="text-xs font-bold text-zinc-950 dark:text-zinc-50 leading-snug">
        {node.title}
      </div>

      <div className="flex items-center justify-between gap-2 text-[10px] text-zinc-500">
        <span className="flex items-center gap-1 truncate">
          <Calendar className="w-3 h-3 shrink-0" />
          {formatDateRange(node.start_date, node.end_date, "No dates")}
        </span>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onOpenPlan(node.id);
          }}
          className="text-zinc-900 dark:text-zinc-100 font-semibold flex items-center gap-0.5 hover:underline shrink-0"
        >
          <span>Task</span>
          <ArrowRight className="w-2.5 h-2.5" />
        </button>
      </div>

      {node.total_tasks > 0 && (
        <div className="h-1 bg-zinc-100 dark:bg-zinc-800 rounded-full overflow-hidden">
          <div className={`h-full rounded-full ${accent.bar}`} style={{ width: `${pct}%` }} />
        </div>
      )}
    </div>
  );
});
