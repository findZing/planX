"use client";

import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { MonthYearPicker } from "@/components/calendar/month-year-picker";
import { PrioritySelect } from "@/components/ui/priority-select";
import { useT } from "@/hooks/use-t";
import type { WhiteboardNode, WorkItemPriority } from "@/types/planx";

interface CalendarToolbarProps {
  viewYear: number;
  viewMonth: number;
  projectStartDate?: string | null;
  nodes: WhiteboardNode[];
  filterPriority: "all" | WorkItemPriority;
  filterNodeId: string;
  onSelectMonthYear: (year: number, monthIndex: number) => void;
  onShiftMonth: (delta: number) => void;
  onJumpToday: () => void;
  onChangePriority: (next: "all" | WorkItemPriority) => void;
  onChangeNode: (nodeId: string) => void;
}

/**
 * Top toolbar for the Calendar Month Grid with Month/Year Picker, navigation, and filters.
 *
 * @param props Active month state, available nodes, filter values, and callbacks.
 */
export function CalendarToolbar({
  viewYear,
  viewMonth,
  projectStartDate,
  nodes,
  filterPriority,
  filterNodeId,
  onSelectMonthYear,
  onShiftMonth,
  onJumpToday,
  onChangePriority,
  onChangeNode,
}: CalendarToolbarProps) {
  const t = useT();

  return (
    <div className="h-14 px-5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-3 shrink-0 flex-wrap">
      <div className="flex items-center gap-2.5">
        <MonthYearPicker
          year={viewYear}
          monthIndex={viewMonth}
          projectStartDate={projectStartDate}
          onSelect={onSelectMonthYear}
        />
        <div className="flex items-center border border-zinc-200 dark:border-zinc-800 rounded-lg overflow-hidden h-8">
          <button
            type="button"
            onClick={() => onShiftMonth(-1)}
            className="px-2 h-full border-r border-zinc-200 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-900"
            aria-label="Previous month"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={onJumpToday}
            className="px-2.5 h-full border-r border-zinc-200 dark:border-zinc-800 text-xs font-semibold hover:bg-zinc-50 dark:hover:bg-zinc-900"
          >
            {t("today")}
          </button>
          <button
            type="button"
            onClick={() => onShiftMonth(1)}
            className="px-2 h-full hover:bg-zinc-50 dark:hover:bg-zinc-900"
            aria-label="Next month"
          >
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <PrioritySelect
          value={filterPriority}
          onChange={onChangePriority}
          includeAllOption
          allLabel={t("allPriorities")}
          className="h-8 px-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-900 text-xs font-semibold text-zinc-900 dark:text-zinc-100"
        />

        <select
          value={filterNodeId}
          onChange={(e) => onChangeNode(e.target.value)}
          className="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-medium text-zinc-700 dark:text-zinc-300"
        >
          <option value="all">{t("allNodes")}</option>
          {nodes.map((n) => (
            <option key={n.id} value={n.id}>
              {n.title}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
