"use client";

import React from "react";
import type { WorkItemPriority } from "@/types/planx";
import { PRIORITY_OPTIONS } from "@/components/ui/priority-badge";

interface PrioritySelectProps {
  value: "all" | WorkItemPriority;
  onChange: (next: "all" | WorkItemPriority) => void;
  includeAllOption?: boolean;
  allLabel?: string;
  className?: string;
}

/**
 * Reusable dropdown selector for choosing a WorkItem priority (or filtering by 'all').
 *
 * @param props Current value, change callback, and optional 'All Priorities' entry.
 */
export function PrioritySelect({
  value,
  onChange,
  includeAllOption = false,
  allLabel = "All Priorities",
  className = "px-2 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs text-zinc-900 dark:text-zinc-100",
}: PrioritySelectProps) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value as "all" | WorkItemPriority)}
      className={className}
    >
      {includeAllOption && <option value="all">{allLabel}</option>}
      {PRIORITY_OPTIONS.map((p) => (
        <option key={p} value={p}>
          {p.charAt(0).toUpperCase() + p.slice(1)}
        </option>
      ))}
    </select>
  );
}
