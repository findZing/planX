"use client";

import React from "react";
import { Pause, Play, RefreshCw } from "lucide-react";
import { useT } from "@/hooks/use-t";
import type { ProjectStatus, RecurrenceStatus } from "@/types/planx";

interface WorkItemRecurringCardProps {
  isRecurringDaily: boolean;
  recurrenceStatus: RecurrenceStatus;
  projectStatus: ProjectStatus;
  onToggleRecurring: (enabled: boolean) => void;
  onTogglePause: (nextStatus: RecurrenceStatus) => void;
}

/**
 * Daily Recurring toggle and Pause/Resume control panel inside WorkItemInspector.
 *
 * @param props Current recurrence state, owning project status, and toggle callbacks.
 */
export function WorkItemRecurringCard({
  isRecurringDaily,
  recurrenceStatus,
  projectStatus,
  onToggleRecurring,
  onTogglePause,
}: WorkItemRecurringCardProps) {
  const t = useT();

  return (
    <div className="p-3 rounded-lg bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <label className="flex items-center gap-1.5 text-xs font-semibold text-zinc-900 dark:text-zinc-100 cursor-pointer">
          <input
            type="checkbox"
            checked={isRecurringDaily}
            onChange={(e) => onToggleRecurring(e.target.checked)}
            className="accent-zinc-950 dark:accent-zinc-100"
          />
          <RefreshCw className="w-3.5 h-3.5" />
          <span>{t("dailyRecurring")}</span>
        </label>

        {isRecurringDaily && (
          <button
            type="button"
            onClick={() =>
              onTogglePause(recurrenceStatus === "paused" ? "active" : "paused")
            }
            className={`h-6 px-2 rounded text-[11px] font-semibold flex items-center gap-1 border ${
              recurrenceStatus === "paused"
                ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950 border-transparent"
                : "bg-white dark:bg-zinc-950 text-zinc-800 dark:text-zinc-200 border-zinc-300 dark:border-zinc-700"
            }`}
          >
            {recurrenceStatus === "paused" ? (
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
        )}
      </div>
      {isRecurringDaily && (
        <div className="text-[10px] text-zinc-500 leading-relaxed">
          {projectStatus === "completed"
            ? "Stopped automatically because this Project is completed."
            : recurrenceStatus === "paused"
              ? "Paused — will not repeat on future days."
              : t("dailyStopHint")}
        </div>
      )}
    </div>
  );
}
