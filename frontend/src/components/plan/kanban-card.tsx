"use client";

import React from "react";
import { useDraggable } from "@dnd-kit/core";
import { CSS } from "@dnd-kit/utilities";
import { Bot, Calendar, MessageSquare, Pause, RefreshCw, User } from "lucide-react";
import type { WorkItem } from "@/types/planx";

interface KanbanCardProps {
  item: WorkItem;
  selected: boolean;
  onSelect: () => void;
}

/**
 * Draggable WorkItem card rendered inside a KanbanColumn.
 *
 * @param props WorkItem data, selection highlight flag, and click handler.
 */
export function KanbanCard({ item, selected, onSelect }: KanbanCardProps) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({
    id: item.id,
    data: { item },
  });

  const style: React.CSSProperties = {
    transform: CSS.Translate.toString(transform),
    opacity: isDragging ? 0.55 : 1,
  };

  const doneSubs = item.subtasks.filter((s) => s.is_completed).length;

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      onClick={onSelect}
      className={`p-3 rounded-lg bg-white dark:bg-zinc-900 border cursor-grab active:cursor-grabbing flex flex-col gap-2 transition-shadow ${
        selected
          ? "border-2 border-zinc-950 dark:border-zinc-50 shadow-md"
          : "border-zinc-200 dark:border-zinc-800 hover:border-zinc-400 dark:hover:border-zinc-600"
      }`}
    >
      <div className="flex items-center justify-between gap-1.5">
        {item.is_recurring_daily ? (
          <span
            className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold ${
              item.recurrence_status === "paused"
                ? "bg-zinc-100 dark:bg-zinc-800 text-zinc-500"
                : "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950"
            }`}
          >
            {item.recurrence_status === "paused" ? (
              <Pause className="w-2.5 h-2.5" />
            ) : (
              <RefreshCw className="w-2.5 h-2.5" />
            )}
            <span>
              {item.recurrence_status === "paused" ? "Daily · Paused" : "Daily"}
            </span>
          </span>
        ) : (
          <span
            className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
              item.priority === "urgent" || item.priority === "high"
                ? "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950"
                : "bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400"
            }`}
          >
            {item.priority}
          </span>
        )}

        {item.subtasks.length > 0 && (
          <span className="text-[10px] font-semibold text-zinc-500">
            {doneSubs}/{item.subtasks.length}
          </span>
        )}
      </div>

      <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50 leading-snug">
        {item.title}
      </div>

      {item.labels.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {item.labels.slice(0, 3).map((lbl) => (
            <span
              key={lbl}
              className="px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-[10px] font-medium text-zinc-600 dark:text-zinc-300"
            >
              {lbl}
            </span>
          ))}
        </div>
      )}

      <div className="flex items-center justify-between text-[10px] text-zinc-500 pt-0.5">
        <div className="flex items-center gap-2 min-w-0">
          {item.assignee && (
            <span
              className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 font-medium max-w-[110px] truncate"
              title={`Assigned to ${item.assignee.display_name} (@${item.assignee.username})`}
            >
              {item.assignee.actor_type === "agent" ? (
                <Bot className="w-2.5 h-2.5 shrink-0" />
              ) : (
                <User className="w-2.5 h-2.5 shrink-0" />
              )}
              <span className="truncate">{item.assignee.display_name}</span>
            </span>
          )}
          {item.comment_count > 0 && (
            <span className="flex items-center gap-0.5 text-zinc-700 dark:text-zinc-300 font-medium">
              <MessageSquare className="w-3 h-3" />
              {item.comment_count}
            </span>
          )}
        </div>
        {(item.start_date || item.due_date) && (
          <span className="flex items-center gap-1">
            <Calendar className="w-2.5 h-2.5" />
            {item.start_date && item.due_date && item.start_date !== item.due_date
              ? `${item.start_date.slice(5)} – ${item.due_date.slice(5)}`
              : (item.due_date || item.start_date || "").slice(5)}
          </span>
        )}
      </div>
    </div>
  );
}
