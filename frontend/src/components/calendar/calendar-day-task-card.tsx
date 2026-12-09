"use client";

import React from "react";
import { CheckCircle2, Circle, Pause, Play } from "lucide-react";
import { useT } from "@/hooks/use-t";
import type { CalendarOccurrence, WorkItem } from "@/types/planx";

interface DailyOccurrenceCardProps {
  occurrence: CalendarOccurrence;
  selected: boolean;
  onSelect: () => void;
  onToggleComplete: () => void;
  onTogglePause: () => void;
}

/**
 * Day Detail card for a Daily Recurring WorkItem occurrence with per-day completion check and pause toggle.
 *
 * @param props Daily occurrence, selection state, and action callbacks.
 */
export function DailyOccurrenceCard({
  occurrence,
  selected,
  onSelect,
  onToggleComplete,
  onTogglePause,
}: DailyOccurrenceCardProps) {
  const t = useT();
  const { work_item: item, is_completed_for_date: isCompleted } = occurrence;

  return (
    <div
      onClick={onSelect}
      className={`p-3.5 rounded-xl bg-white dark:bg-zinc-900 border flex items-center justify-between gap-3 cursor-pointer ${
        selected
          ? "border-2 border-zinc-950 dark:border-zinc-100"
          : "border-zinc-200 dark:border-zinc-800"
      }`}
    >
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onToggleComplete();
          }}
          className="text-zinc-900 dark:text-zinc-100 shrink-0"
          aria-label="Toggle daily completion"
        >
          {isCompleted ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-600" />
          ) : (
            <Circle className="w-5 h-5 text-zinc-400" />
          )}
        </button>
        <div className="flex flex-col min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`text-sm font-semibold truncate ${
                isCompleted
                  ? "line-through text-zinc-400"
                  : "text-zinc-950 dark:text-zinc-50"
              }`}
            >
              {item.title}
            </span>
            <span className="px-1.5 py-0.5 rounded bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[10px] font-bold">
              ↻ Daily
            </span>
            <span className="px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 text-[10px] font-bold uppercase">
              {item.priority}
            </span>
          </div>
          <span className="text-[11px] text-zinc-500">
            {item.node_title} ·{" "}
            {isCompleted ? "Completed for this day" : "Repeats daily"}
          </span>
        </div>
      </div>

      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onTogglePause();
        }}
        className="h-7 px-2.5 rounded-md border border-zinc-200 dark:border-zinc-700 text-[11px] font-semibold flex items-center gap-1 shrink-0"
      >
        {item.recurrence_status === "paused" ? (
          <>
            <Play className="w-3 h-3" />
            <span>{t("resume")}</span>
          </>
        ) : (
          <>
            <Pause className="w-3 h-3" />
            <span>{t("pause")}</span>
          </>
        )}
      </button>
    </div>
  );
}

interface RegularTaskCardProps {
  item: WorkItem;
  selected: boolean;
  onSelect: () => void;
}

/**
 * Day Detail card for a standard scheduled WorkItem.
 *
 * @param props Scheduled WorkItem, selection state, and click handler.
 */
export function RegularTaskCard({ item, selected, onSelect }: RegularTaskCardProps) {
  const isDone = item.column_role === "done";

  return (
    <div
      onClick={onSelect}
      className={`p-3.5 rounded-xl bg-white dark:bg-zinc-900 border flex items-center justify-between gap-3 cursor-pointer ${
        selected
          ? "border-2 border-zinc-950 dark:border-zinc-100"
          : "border-zinc-200 dark:border-zinc-800"
      }`}
    >
      <div className="flex flex-col min-w-0">
        <div className="flex items-center gap-2">
          <span
            className={`text-sm font-semibold truncate ${
              isDone ? "line-through text-zinc-400" : "text-zinc-950 dark:text-zinc-50"
            }`}
          >
            {item.title}
          </span>
          <span
            className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
              item.priority === "urgent" || item.priority === "high"
                ? "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950"
                : "bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400"
            }`}
          >
            {item.priority}
          </span>
        </div>
        <span className="text-[11px] text-zinc-500">
          {item.node_title} · {item.column_name}
          {item.comment_count > 0 ? ` · 💬 ${item.comment_count}` : ""}
        </span>
      </div>
      <span className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-[11px] font-semibold text-zinc-700 dark:text-zinc-300 shrink-0">
        {item.column_name}
      </span>
    </div>
  );
}
