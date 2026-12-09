"use client";

import React from "react";
import { Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { InspectorPanel } from "@/components/ui/inspector-panel";
import type { UpdateEdgePayload } from "@/types/api-payloads";
import type { WhiteboardEdge } from "@/types/planx";

interface EdgeInspectorProps {
  edge: WhiteboardEdge;
  errorMsg: string | null;
  onDismissError: () => void;
  onClose: () => void;
  onUpdate: (payload: UpdateEdgePayload) => void;
  onDelete: () => void;
}

/**
 * Right-panel inspector for editing a WhiteboardEdge's label and line style.
 *
 * @param props Selected edge, error state, and mutation callbacks.
 */
export function EdgeInspector({
  edge,
  errorMsg,
  onDismissError,
  onClose,
  onUpdate,
  onDelete,
}: EdgeInspectorProps) {
  return (
    <InspectorPanel
      title={
        <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          Edge Connector
        </span>
      }
      onClose={onClose}
    >
      <ErrorBanner message={errorMsg} onDismiss={onDismissError} />

      <div className="flex flex-col gap-1">
        <label className="text-[11px] font-semibold text-zinc-500">Label</label>
        <input
          type="text"
          defaultValue={edge.label}
          key={edge.id}
          onBlur={(e) => onUpdate({ label: e.target.value })}
          placeholder="e.g. API Ready"
          className="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs"
        />
      </div>

      <div className="flex gap-2">
        {(["solid", "dashed"] as const).map((style) => (
          <button
            key={style}
            type="button"
            onClick={() => onUpdate({ line_style: style })}
            className={`flex-1 h-8 rounded-md text-xs font-semibold capitalize border ${
              edge.line_style === style
                ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950"
                : "border-zinc-200 dark:border-zinc-800 text-zinc-600"
            }`}
          >
            {style}
          </button>
        ))}
      </div>

      <button
        type="button"
        onClick={onDelete}
        className="h-8 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs text-red-600 flex items-center justify-center gap-1.5"
      >
        <Trash2 className="w-3.5 h-3.5" />
        <span>Delete Edge</span>
      </button>
    </InspectorPanel>
  );
}
