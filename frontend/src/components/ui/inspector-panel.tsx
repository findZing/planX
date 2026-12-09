"use client";

import React from "react";
import { X } from "lucide-react";

interface InspectorPanelProps {
  title: React.ReactNode;
  onClose?: () => void;
  widthClassName?: string;
  children: React.ReactNode;
}

/**
 * Standard right-side inspector drawer shell with header and optional close button.
 *
 * @param props Header title, close callback, width override, and body content.
 */
export function InspectorPanel({
  title,
  onClose,
  widthClassName = "w-80",
  children,
}: InspectorPanelProps) {
  return (
    <aside
      className={`${widthClassName} shrink-0 border-l border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 flex flex-col overflow-hidden`}
    >
      <div className="px-4 py-3 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
        <div className="text-xs font-semibold text-zinc-900 dark:text-zinc-100 truncate">
          {title}
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 shrink-0"
            aria-label="Close panel"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>
      <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4">{children}</div>
    </aside>
  );
}
