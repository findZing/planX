/**
 * Calendar month grid generation and per-day task indexing utilities.
 */

import type { CalendarData, CalendarOccurrence, Project, WorkItem, WorkItemPriority } from "@/types/planx";
import { toIsoDate } from "@/lib/date-utils";

export interface CalendarGridCell {
  date: Date;
  iso: string;
  inMonth: boolean;
}

export interface DayTaskBucket {
  regular: WorkItem[];
  daily: CalendarOccurrence[];
}

/**
 * Build a 35-day (5-week, Monday-first) month grid starting from the Monday on or before the 1st.
 *
 * @param year Four-digit calendar year.
 * @param month Zero-based month index (0..11).
 * @returns Ordered array of 35 CalendarGridCell entries.
 */
export function buildMonthGrid(year: number, month: number): CalendarGridCell[] {
  const first = new Date(year, month, 1);
  const startOffset = (first.getDay() + 6) % 7; // Monday = 0
  const gridStart = new Date(year, month, 1 - startOffset);
  const cells: CalendarGridCell[] = [];
  for (let i = 0; i < 35; i += 1) {
    const d = new Date(gridStart);
    d.setDate(gridStart.getDate() + i);
    cells.push({
      date: d,
      iso: toIsoDate(d),
      inMonth: d.getMonth() === month,
    });
  }
  return cells;
}

/**
 * Check whether an ISO date falls within a Project's optional start/end bounds.
 *
 * @param project Project with optional start_date / end_date.
 * @param iso Candidate ISO YYYY-MM-DD date string.
 * @returns True if within bounds (or bounds are open).
 */
export function isDateInProject(project: Project, iso: string): boolean {
  if (project.start_date && iso < project.start_date) return false;
  if (project.end_date && iso > project.end_date) return false;
  return true;
}

/**
 * Pre-index scheduled tasks and daily occurrences by ISO date for O(1) cell lookups.
 *
 * @param data CalendarData returned from the backend API.
 * @param gridDates List of ISO dates currently visible in the month grid.
 * @param filterPriority Active priority filter ('all' or specific priority).
 * @param filterNode Active node ID filter ('all' or specific node UUID).
 * @returns Map from ISO date string to filtered regular items and daily occurrences.
 */
export function indexCalendarTasksByDay(
  data: CalendarData | undefined,
  gridDates: string[],
  filterPriority: "all" | WorkItemPriority,
  filterNode: string
): Map<string, DayTaskBucket> {
  const map = new Map<string, DayTaskBucket>();
  for (const iso of gridDates) {
    map.set(iso, { regular: [], daily: [] });
  }
  if (!data) return map;

  const matchesFilter = (item: WorkItem): boolean => {
    if (filterPriority !== "all" && item.priority !== filterPriority) return false;
    if (filterNode !== "all" && item.node_id !== filterNode) return false;
    return true;
  };

  for (const item of data.scheduled_items) {
    if (!matchesFilter(item)) continue;
    const start = item.start_date || item.due_date;
    const end = item.due_date || item.start_date;
    if (!start || !end) continue;
    for (const iso of gridDates) {
      if (iso >= start && iso <= end) {
        map.get(iso)?.regular.push(item);
      }
    }
  }

  for (const occ of data.daily_occurrences) {
    if (!occ.occurrence_date || !matchesFilter(occ.work_item)) continue;
    const bucket = map.get(occ.occurrence_date);
    if (bucket) {
      bucket.daily.push(occ);
    } else {
      map.set(occ.occurrence_date, { regular: [], daily: [occ] });
    }
  }

  return map;
}
