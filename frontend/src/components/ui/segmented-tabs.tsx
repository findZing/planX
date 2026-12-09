"use client";

import React from "react";

export interface SegmentedTabItem<T extends string> {
  id: T;
  label: React.ReactNode;
}

interface SegmentedTabsProps<T extends string> {
  items: SegmentedTabItem<T>[];
  value: T;
  onChange: (next: T) => void;
}

/**
 * Monochrome segmented tab switcher used across inspector panels (e.g. Details | Comments).
 *
 * @param props Tab items, active tab id, and selection callback.
 */
export function SegmentedTabs<T extends string>({
  items,
  value,
  onChange,
}: SegmentedTabsProps<T>) {
  return (
    <div className="flex items-center p-0.5 rounded-lg bg-zinc-100 dark:bg-zinc-900">
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          onClick={() => onChange(item.id)}
          className={`flex-1 py-1 text-xs font-medium rounded-md transition-colors flex items-center justify-center gap-1 ${
            value === item.id
              ? "bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 shadow-xs"
              : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200"
          }`}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
