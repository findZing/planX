"use client";

import React from "react";
import type { WorkItemPriority } from "@/types/planx";

export const PRIORITY_OPTIONS: WorkItemPriority[] = ["low", "medium", "high", "urgent"];

const PRIORITY_STYLES: Record<WorkItemPriority, string> = {
  urgent: "bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300",
  high: "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300",
  medium: "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300",
  low: "bg-zinc-100/70 text-zinc-500 dark:bg-zinc-900 dark:text-zinc-400",
};

interface PriorityBadgeProps {
  priority: WorkItemPriority;
  className?: string;
}

/**
 * Compact monochrome-compatible pill displaying a WorkItem's priority level.
 *
 * @param props Priority level and optional extra classes.
 */
export function PriorityBadge({ priority, className = "" }: PriorityBadgeProps) {
  return (
    <span
      className={`text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded ${PRIORITY_STYLES[priority]} ${className}`}
    >
      {priority}
    </span>
  );
}
