"use client";

import React from "react";
import { MessageSquare } from "lucide-react";
import {
  isDateInProject,
  type CalendarGridCell,
  type DayTaskBucket,
} from "@/lib/calendar-grid";
import type { Project } from "@/types/planx";

const WEEKDAY_HEADERS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];

interface CalendarMonthGridProps {
  project: Project;
  gridCells: CalendarGridCell[];
  todayIso: string;
  tasksByDay: Map<string, DayTaskBucket>;
  dayCommentMap: Map<string, number>;
  onSelectDay: (isoDate: string) => void;
}

/**
 * 5-week Monday-first Calendar Month Grid displaying scheduled tasks, daily occurrences, and day comment indicators.
 *
 * @param props Owning project bounds, precomputed grid cells, indexed tasks/comments, and day click handler.
 */
export function CalendarMonthGrid({
  project,
  gridCells,
  todayIso,
  tasksByDay,
  dayCommentMap,
  onSelectDay,
}: CalendarMonthGridProps) {
  return (
    <>
      <div className="grid grid-cols-7 border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/50 shrink-0">
        {WEEKDAY_HEADERS.map((d) => (
          <div
            key={d}
            className="h-7 px-2.5 flex items-center text-[10px] font-bold text-zinc-500 border-r last:border-r-0 border-zinc-200 dark:border-zinc-800"
          >
            {d}
          </div>
        ))}
      </div>

      <div className="flex-1 grid grid-cols-7 grid-rows-5 overflow-hidden">
        {gridCells.map(({ date: dayObj, iso, inMonth }) => {
          const inProject = isDateInProject(project, iso);
          const isToday = iso === todayIso;
          const bucket = tasksByDay.get(iso);
          const regular = bucket?.regular ?? [];
          const daily = bucket?.daily ?? [];
          const commentCount = dayCommentMap.get(iso) || 0;

          return (
            <div
              key={iso}
              onClick={() => onSelectDay(iso)}
              className={`p-1.5 border-r border-b border-zinc-200 dark:border-zinc-800 flex flex-col gap-1 overflow-hidden cursor-pointer transition-colors ${
                !inProject
                  ? "bg-zinc-100/80 dark:bg-zinc-900/70 opacity-50"
                  : "hover:bg-zinc-50 dark:hover:bg-zinc-900/40"
              }`}
            >
              <div className="flex items-center justify-between">
                <span
                  className={`text-[11px] font-semibold w-5 h-5 flex items-center justify-center rounded-full ${
                    isToday
                      ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950"
                      : inMonth
                        ? "text-zinc-900 dark:text-zinc-100"
                        : "text-zinc-400"
                  }`}
                >
                  {dayObj.getDate()}
                </span>
                {commentCount > 0 && (
                  <span className="text-[10px] font-semibold text-zinc-500 flex items-center gap-0.5">
                    <MessageSquare className="w-2.5 h-2.5" />
                    {commentCount}
                  </span>
                )}
              </div>

              {daily.slice(0, 2).map((occ) => (
                <div
                  key={`m-daily-${occ.work_item.id}`}
                  className={`px-1.5 py-0.5 rounded border border-dashed text-[10px] truncate ${
                    occ.is_completed_for_date
                      ? "border-zinc-300 dark:border-zinc-700 text-zinc-400 line-through"
                      : "border-zinc-900 dark:border-zinc-200 text-zinc-900 dark:text-zinc-100 font-medium"
                  }`}
                >
                  ↻ {occ.work_item.title}
                </div>
              ))}

              {regular.slice(0, 3).map((item) => (
                <div
                  key={item.id}
                  className="px-1.5 py-0.5 rounded bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[10px] font-medium truncate"
                >
                  {item.title}
                </div>
              ))}

              {regular.length + daily.length > 5 && (
                <span className="text-[9px] text-zinc-400 font-semibold">
                  +{regular.length + daily.length - 5} more
                </span>
              )}
            </div>
          );
        })}
      </div>
    </>
  );
}
