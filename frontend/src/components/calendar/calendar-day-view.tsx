"use client";

import React, { useState } from "react";
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  MessageSquare,
  Plus,
  RefreshCw,
} from "lucide-react";
import {
  DailyOccurrenceCard,
  RegularTaskCard,
} from "@/components/calendar/calendar-day-task-card";
import { CommentThread } from "@/components/comments/comment-thread";
import { ErrorBanner } from "@/components/ui/error-banner";
import { PrioritySelect } from "@/components/ui/priority-select";
import { useT } from "@/hooks/use-t";
import type {
  CalendarOccurrence,
  WhiteboardNode,
  WorkItem,
  WorkItemPriority,
} from "@/types/planx";

interface CalendarDayViewProps {
  projectId: string;
  activeDayIso: string;
  daily: CalendarOccurrence[];
  regular: WorkItem[];
  eligibleNodes: WhiteboardNode[];
  filterPriority: "all" | WorkItemPriority;
  selectedItemId: string | null;
  errorMsg: string | null;
  onDismissError: () => void;
  onBackToMonth: () => void;
  onChangePriority: (next: "all" | WorkItemPriority) => void;
  onShiftDay: (delta: number) => void;
  onJumpToday: () => void;
  onQuickAdd: (payload: {
    nodeId: string;
    title: string;
    dayIso: string;
    isDaily: boolean;
  }) => void;
  onSelectItem: (itemId: string) => void;
  onToggleDailyLog: (itemId: string, logDate: string, isCompleted: boolean) => void;
  onTogglePause: (itemId: string, paused: boolean) => void;
}

/**
 * Day Detail workspace showing quick-add bar, daily & regular tasks for a single date, and Day Comments.
 *
 * @param props Active ISO date, filtered task lists, eligible nodes, and interaction callbacks.
 */
export function CalendarDayView({
  projectId,
  activeDayIso,
  daily,
  regular,
  eligibleNodes,
  filterPriority,
  selectedItemId,
  errorMsg,
  onDismissError,
  onBackToMonth,
  onChangePriority,
  onShiftDay,
  onJumpToday,
  onQuickAdd,
  onSelectItem,
  onToggleDailyLog,
  onTogglePause,
}: CalendarDayViewProps) {
  const t = useT();
  const [quickTitle, setQuickTitle] = useState("");
  const [quickNodeId, setQuickNodeId] = useState("");
  const [quickDaily, setQuickDaily] = useState(false);

  const chosenNodeId =
    eligibleNodes.find((n) => n.id === quickNodeId)?.id || eligibleNodes[0]?.id || "";

  const handleQuickAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickTitle.trim() || !chosenNodeId) return;
    onQuickAdd({
      nodeId: chosenNodeId,
      title: quickTitle.trim(),
      dayIso: activeDayIso,
      isDaily: quickDaily,
    });
    setQuickTitle("");
    setQuickDaily(false);
  };

  return (
    <div className="flex-1 flex flex-col overflow-hidden bg-zinc-50 dark:bg-zinc-950">
      <div className="bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 px-6 py-4 flex items-center justify-between gap-4 shrink-0 flex-wrap">
        <div className="flex flex-col gap-1">
          <button
            type="button"
            onClick={onBackToMonth}
            className="text-xs font-semibold text-zinc-500 hover:text-zinc-950 dark:hover:text-zinc-50 flex items-center gap-1 w-fit"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>{t("backToMonth")}</span>
          </button>
          <h2 className="text-lg font-bold text-zinc-950 dark:text-zinc-50">
            {activeDayIso}
          </h2>
        </div>

        <div className="flex items-center gap-2">
          <PrioritySelect
            value={filterPriority}
            onChange={onChangePriority}
            includeAllOption
            allLabel={t("allPriorities")}
            className="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-semibold text-zinc-900 dark:text-zinc-100"
          />

          <div className="flex items-center border border-zinc-200 dark:border-zinc-800 rounded-lg overflow-hidden bg-white dark:bg-zinc-900">
            <button
              type="button"
              onClick={() => onShiftDay(-1)}
              className="px-2.5 py-1.5 border-r border-zinc-200 dark:border-zinc-800 text-xs hover:bg-zinc-50 dark:hover:bg-zinc-800"
              aria-label="Previous day"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={onJumpToday}
              className="px-3 py-1.5 border-r border-zinc-200 dark:border-zinc-800 text-xs font-semibold"
            >
              {t("today")}
            </button>
            <button
              type="button"
              onClick={() => onShiftDay(1)}
              className="px-2.5 py-1.5 text-xs hover:bg-zinc-50 dark:hover:bg-zinc-800"
              aria-label="Next day"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 flex flex-col gap-5">
        <form
          onSubmit={handleQuickAdd}
          className="p-3 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-wrap items-center gap-2"
        >
          <Plus className="w-4 h-4 text-zinc-400" />
          <input
            type="text"
            value={quickTitle}
            onChange={(e) => setQuickTitle(e.target.value)}
            disabled={eligibleNodes.length === 0}
            placeholder={
              eligibleNodes.length === 0
                ? "No Node covers this date (strict timeline active)"
                : `Add work item for ${activeDayIso}...`
            }
            className="flex-1 min-w-[180px] text-xs bg-transparent text-zinc-950 dark:text-zinc-50 focus:outline-none"
          />
          <label className="h-7 px-2 rounded-md bg-zinc-100 dark:bg-zinc-800 text-[11px] font-semibold flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={quickDaily}
              onChange={(e) => setQuickDaily(e.target.checked)}
            />
            <RefreshCw className="w-3 h-3" />
            <span>Daily</span>
          </label>
          <select
            value={chosenNodeId}
            onChange={(e) => setQuickNodeId(e.target.value)}
            disabled={eligibleNodes.length === 0}
            className="h-7 px-2 rounded-md border border-zinc-200 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 text-[11px] font-semibold"
          >
            {eligibleNodes.map((n) => (
              <option key={n.id} value={n.id}>
                {n.title}
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={!quickTitle.trim() || !chosenNodeId}
            className="h-7 px-3 rounded-md bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs font-semibold disabled:opacity-40"
          >
            Add
          </button>
        </form>

        <ErrorBanner message={errorMsg} onDismiss={onDismissError} />

        <div className="flex flex-col gap-2.5">
          {daily.map((occ) => (
            <DailyOccurrenceCard
              key={`daily-${occ.work_item.id}`}
              occurrence={occ}
              selected={selectedItemId === occ.work_item.id}
              onSelect={() => onSelectItem(occ.work_item.id)}
              onToggleComplete={() =>
                onToggleDailyLog(
                  occ.work_item.id,
                  activeDayIso,
                  !occ.is_completed_for_date
                )
              }
              onTogglePause={() =>
                onTogglePause(
                  occ.work_item.id,
                  occ.work_item.recurrence_status !== "paused"
                )
              }
            />
          ))}

          {regular.map((item) => (
            <RegularTaskCard
              key={item.id}
              item={item}
              selected={selectedItemId === item.id}
              onSelect={() => onSelectItem(item.id)}
            />
          ))}

          {daily.length === 0 && regular.length === 0 && (
            <div className="py-8 text-center text-xs text-zinc-400 border border-dashed border-zinc-200 dark:border-zinc-800 rounded-xl">
              No tasks scheduled on {activeDayIso}.
            </div>
          )}
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-3 min-h-[260px]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-zinc-950 dark:text-zinc-50 flex items-center gap-1.5">
              <MessageSquare className="w-3.5 h-3.5" />
              <span>
                {t("dayComments")} · {activeDayIso}
              </span>
            </span>
            <span className="text-[10px] text-zinc-400">Markdown + Image</span>
          </div>
          <CommentThread
            projectId={projectId}
            targetType="calendar_day"
            targetDate={activeDayIso}
          />
        </div>
      </div>
    </div>
  );
}
