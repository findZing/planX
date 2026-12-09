"use client";

import React from "react";
import { useT } from "@/hooks/use-t";
import type { ProjectStatus, WorkItem } from "@/types/planx";

interface CalendarMonthSidebarProps {
  projectStatus: ProjectStatus;
  recurringItems: WorkItem[];
  unscheduledItems: WorkItem[];
  onTogglePause: (itemId: string, paused: boolean) => void;
  onJumpToPlan: (nodeId: string) => void;
}

/**
 * Right sidebar in Calendar Month View listing Daily Recurring tasks and Unscheduled tasks.
 *
 * @param props Project status, recurring/unscheduled item lists, and action callbacks.
 */
export function CalendarMonthSidebar({
  projectStatus,
  recurringItems,
  unscheduledItems,
  onTogglePause,
  onJumpToPlan,
}: CalendarMonthSidebarProps) {
  const t = useT();

  return (
    <aside className="w-72 shrink-0 bg-zinc-50 dark:bg-zinc-950 border-l border-zinc-200 dark:border-zinc-800 p-4 flex flex-col gap-5 overflow-y-auto">
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
            {t("dailyRecurring")}
          </span>
          <span className="text-[11px] font-bold">{recurringItems.length}</span>
        </div>
        {recurringItems.length === 0 ? (
          <span className="text-xs text-zinc-400">No daily recurring tasks.</span>
        ) : (
          recurringItems.map((item) => (
            <div
              key={item.id}
              className="p-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-1.5"
            >
              <div className="flex items-center justify-between">
                <span
                  className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                    item.recurrence_status === "paused" || projectStatus === "completed"
                      ? "bg-zinc-100 text-zinc-500 dark:bg-zinc-800"
                      : "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                  }`}
                >
                  {projectStatus === "completed"
                    ? "Stopped (Project Done)"
                    : item.recurrence_status === "paused"
                      ? t("paused")
                      : t("active")}
                </span>
                <button
                  type="button"
                  onClick={() =>
                    onTogglePause(item.id, item.recurrence_status !== "paused")
                  }
                  className="text-[10px] font-semibold text-zinc-600 dark:text-zinc-300 hover:underline"
                >
                  {item.recurrence_status === "paused" ? t("resume") : t("pause")}
                </button>
              </div>
              <span className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                {item.title}
              </span>
            </div>
          ))
        )}
      </div>

      <div className="h-px bg-zinc-200 dark:bg-zinc-800" />

      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
            {t("unscheduledTasks")}
          </span>
          <span className="text-[11px] font-bold">{unscheduledItems.length}</span>
        </div>
        {unscheduledItems.map((item) => (
          <div
            key={item.id}
            onClick={() => onJumpToPlan(item.node_id)}
            className="p-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 cursor-pointer hover:border-zinc-500 flex flex-col gap-1"
          >
            <span className="text-[10px] text-zinc-500">{item.node_title}</span>
            <span className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
              {item.title}
            </span>
          </div>
        ))}
      </div>
    </aside>
  );
}
