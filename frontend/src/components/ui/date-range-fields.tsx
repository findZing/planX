"use client";

import React from "react";

interface DateRangeFieldsProps {
  startLabel: string;
  endLabel: string;
  startValue: string | null | undefined;
  endValue: string | null | undefined;
  minDate?: string | null;
  maxDate?: string | null;
  onStartChange: (next: string | null) => void;
  onEndChange: (next: string | null) => void;
}

/**
 * Paired Start / End (or Due) HTML date inputs respecting optional parent timeline bounds.
 *
 * @param props Labels, current ISO values, optional min/max bounds, and change handlers.
 */
export function DateRangeFields({
  startLabel,
  endLabel,
  startValue,
  endValue,
  minDate,
  maxDate,
  onStartChange,
  onEndChange,
}: DateRangeFieldsProps) {
  return (
    <div className="grid grid-cols-2 gap-2">
      <div className="flex flex-col gap-1">
        <label className="text-[11px] font-medium text-zinc-500">{startLabel}</label>
        <input
          type="date"
          value={startValue || ""}
          min={minDate || undefined}
          max={maxDate || undefined}
          onChange={(e) => onStartChange(e.target.value || null)}
          className="px-2 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-[11px] text-zinc-900 dark:text-zinc-100"
        />
      </div>
      <div className="flex flex-col gap-1">
        <label className="text-[11px] font-medium text-zinc-500">{endLabel}</label>
        <input
          type="date"
          value={endValue || ""}
          min={startValue || minDate || undefined}
          max={maxDate || undefined}
          onChange={(e) => onEndChange(e.target.value || null)}
          className="px-2 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-[11px] text-zinc-900 dark:text-zinc-100"
        />
      </div>
    </div>
  );
}
