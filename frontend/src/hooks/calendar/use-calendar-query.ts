"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  buildMonthGrid,
  indexCalendarTasksByDay,
} from "@/lib/calendar-grid";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type { WorkItem, WorkItemPriority } from "@/types/planx";

interface UseCalendarQueryOptions {
  projectId: string;
  viewYear: number;
  viewMonth: number;
  filterPriority: "all" | WorkItemPriority;
  filterNodeId: string;
}

/**
 * Fetch Calendar data for the visible 5-week window and pre-index tasks and comments by ISO date.
 *
 * @param options Project scope, active month, and priority/node filter criteria.
 * @returns Query status, grid cells, pre-indexed per-day task map, comment count map, and flat items.
 */
export function useCalendarQuery({
  projectId,
  viewYear,
  viewMonth,
  filterPriority,
  filterNodeId,
}: UseCalendarQueryOptions) {
  const gridCells = useMemo(
    () => buildMonthGrid(viewYear, viewMonth),
    [viewYear, viewMonth]
  );
  const gridDates = useMemo(() => gridCells.map((c) => c.iso), [gridCells]);
  const rangeStart = gridCells[0].iso;
  const rangeEnd = gridCells[gridCells.length - 1].iso;

  const query = useQuery({
    queryKey: queryKeys.calendarRange(projectId, rangeStart, rangeEnd),
    queryFn: () => apiClient.getCalendar(projectId, rangeStart, rangeEnd),
  });

  const tasksByDay = useMemo(
    () =>
      indexCalendarTasksByDay(query.data, gridDates, filterPriority, filterNodeId),
    [query.data, gridDates, filterPriority, filterNodeId]
  );

  const dayCommentMap = useMemo(() => {
    const map = new Map<string, number>();
    if (!query.data) return map;
    for (const entry of query.data.day_comment_counts) {
      map.set(entry.target_date, entry.count);
    }
    return map;
  }, [query.data]);

  const allWorkItems = useMemo<WorkItem[]>(() => {
    if (!query.data) return [];
    return [
      ...query.data.scheduled_items,
      ...query.data.recurring_items,
      ...query.data.unscheduled_items,
    ];
  }, [query.data]);

  return {
    ...query,
    gridCells,
    tasksByDay,
    dayCommentMap,
    allWorkItems,
  };
}
