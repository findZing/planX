"use client";

import React, { useMemo, useState } from "react";
import { CalendarDayView } from "@/components/calendar/calendar-day-view";
import { CalendarMonthGrid } from "@/components/calendar/calendar-month-grid";
import { CalendarMonthSidebar } from "@/components/calendar/calendar-month-sidebar";
import { CalendarToolbar } from "@/components/calendar/calendar-toolbar";
import { WorkItemInspector } from "@/components/plan/work-item-inspector";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useCalendarMutations } from "@/hooks/calendar/use-calendar-mutations";
import { useCalendarQuery } from "@/hooks/calendar/use-calendar-query";
import { shiftIsoDate, shiftMonth, toIsoDate } from "@/lib/date-utils";
import { useUiStore } from "@/stores/ui-store";
import type { WorkItemPriority } from "@/types/planx";

interface CalendarWorkspaceProps {
  projectId: string;
  onJumpToPlan: (nodeId: string) => void;
}

/**
 * Tasks-only Calendar workspace orchestrating Month Grid View, Day Detail View, and WorkItemInspector.
 *
 * @param props Owning Project ID and callback to jump to a Node's Kanban Plan.
 */
export function CalendarWorkspace({ projectId, onJumpToPlan }: CalendarWorkspaceProps) {
  const rightPanelOpen = useUiStore((s) => s.rightPanelOpen);
  const setRightPanelOpen = useUiStore((s) => s.setRightPanelOpen);

  const today = useMemo(() => new Date(), []);
  const todayIso = useMemo(() => toIsoDate(today), [today]);

  const [viewYear, setViewYear] = useState(today.getFullYear());
  const [viewMonth, setViewMonth] = useState(today.getMonth());
  const [filterPriority, setFilterPriority] = useState<"all" | WorkItemPriority>("all");
  const [filterNodeId, setFilterNodeId] = useState<string>("all");
  const [activeDayIso, setActiveDayIso] = useState<string | null>(null);
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    data: cal,
    isLoading,
    gridCells,
    tasksByDay,
    dayCommentMap,
    allWorkItems,
  } = useCalendarQuery({
    projectId,
    viewYear,
    viewMonth,
    filterPriority,
    filterNodeId,
  });

  const { quickAdd, toggleDailyLog, togglePause } = useCalendarMutations({
    projectId,
    onQuickAdded: () => setErrorMsg(null),
    onError: setErrorMsg,
  });

  const selectedItem = useMemo(
    () => allWorkItems.find((w) => w.id === selectedItemId) || null,
    [allWorkItems, selectedItemId]
  );

  const selectedItemNode = useMemo(
    () => (selectedItem && cal ? cal.nodes.find((n) => n.id === selectedItem.node_id) : undefined),
    [selectedItem, cal]
  );

  if (isLoading || !cal) {
    return (
      <div className="flex-1 flex items-center justify-center text-xs text-zinc-400">
        Loading Calendar...
      </div>
    );
  }

  const handleShiftMonth = (delta: number) => {
    const next = shiftMonth(viewYear, viewMonth, delta);
    setViewYear(next.year);
    setViewMonth(next.month);
  };

  const handleShiftActiveDay = (delta: number) => {
    if (!activeDayIso) return;
    const nextIso = shiftIsoDate(activeDayIso, delta);
    const [y, m] = nextIso.split("-").map(Number);
    setActiveDayIso(nextIso);
    setViewYear(y);
    setViewMonth(m - 1);
  };

  if (activeDayIso) {
    const dayBucket = tasksByDay.get(activeDayIso) ?? { regular: [], daily: [] };
    const eligibleNodes = cal.nodes.filter((n) => {
      const minD = n.start_date || cal.project.start_date;
      const maxD = n.end_date || cal.project.end_date;
      if (minD && activeDayIso < minD) return false;
      if (maxD && activeDayIso > maxD) return false;
      return true;
    });

    return (
      <div className="flex-1 flex overflow-hidden">
        <CalendarDayView
          projectId={projectId}
          activeDayIso={activeDayIso}
          daily={dayBucket.daily}
          regular={dayBucket.regular}
          eligibleNodes={eligibleNodes}
          filterPriority={filterPriority}
          selectedItemId={selectedItemId}
          errorMsg={errorMsg}
          onDismissError={() => setErrorMsg(null)}
          onBackToMonth={() => {
            setActiveDayIso(null);
            setSelectedItemId(null);
          }}
          onChangePriority={setFilterPriority}
          onShiftDay={handleShiftActiveDay}
          onJumpToday={() => {
            setActiveDayIso(todayIso);
            setViewYear(today.getFullYear());
            setViewMonth(today.getMonth());
          }}
          onQuickAdd={(payload) => quickAdd.mutate(payload)}
          onSelectItem={(itemId) => {
            setSelectedItemId(itemId);
            setRightPanelOpen(true);
          }}
          onToggleDailyLog={(itemId, logDate, isCompleted) =>
            toggleDailyLog.mutate({ itemId, logDate, isCompleted })
          }
          onTogglePause={(itemId, paused) => togglePause.mutate({ itemId, paused })}
        />

        {rightPanelOpen && selectedItem && (
          <WorkItemInspector
            project={cal.project}
            node={selectedItemNode}
            item={selectedItem}
            onClose={() => setSelectedItemId(null)}
            onDeleted={() => setSelectedItemId(null)}
            onJumpToPlan={onJumpToPlan}
          />
        )}
      </div>
    );
  }

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-1 flex flex-col overflow-hidden bg-white dark:bg-zinc-950">
        <CalendarToolbar
          viewYear={viewYear}
          viewMonth={viewMonth}
          projectStartDate={cal.project.start_date}
          nodes={cal.nodes}
          filterPriority={filterPriority}
          filterNodeId={filterNodeId}
          onSelectMonthYear={(nextYear, nextMonth) => {
            setViewYear(nextYear);
            setViewMonth(nextMonth);
          }}
          onShiftMonth={handleShiftMonth}
          onJumpToday={() => {
            setViewYear(today.getFullYear());
            setViewMonth(today.getMonth());
          }}
          onChangePriority={setFilterPriority}
          onChangeNode={setFilterNodeId}
        />

        {errorMsg && (
          <div className="px-5 pt-2">
            <ErrorBanner message={errorMsg} onDismiss={() => setErrorMsg(null)} />
          </div>
        )}

        <CalendarMonthGrid
          project={cal.project}
          gridCells={gridCells}
          todayIso={todayIso}
          tasksByDay={tasksByDay}
          dayCommentMap={dayCommentMap}
          onSelectDay={setActiveDayIso}
        />
      </div>

      {rightPanelOpen && (
        <CalendarMonthSidebar
          projectStatus={cal.project.status}
          recurringItems={cal.recurring_items}
          unscheduledItems={cal.unscheduled_items}
          onTogglePause={(itemId, paused) => togglePause.mutate({ itemId, paused })}
          onJumpToPlan={onJumpToPlan}
        />
      )}
    </div>
  );
}
