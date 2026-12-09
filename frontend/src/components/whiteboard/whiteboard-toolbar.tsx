"use client";

import React from "react";
import { PlusSquare, Sparkles, StickyNote as StickyNoteIcon } from "lucide-react";
import { useT } from "@/hooks/use-t";

interface WhiteboardToolbarProps {
  onAddNode: () => void;
  onAddNote: () => void;
  onAutoLayout: () => void;
}

/**
 * Top canvas action bar for creating Stage Nodes, Sticky Notes, and triggering DAG auto-layout.
 *
 * @param props Toolbar action callbacks.
 */
export function WhiteboardToolbar({
  onAddNode,
  onAddNote,
  onAutoLayout,
}: WhiteboardToolbarProps) {
  const t = useT();

  return (
    <div className="h-13 shrink-0 px-4 bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-3">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onAddNode}
          className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5"
        >
          <PlusSquare className="w-3.5 h-3.5" />
          <span>{t("addNode")}</span>
        </button>
        <button
          type="button"
          onClick={onAddNote}
          className="h-8 px-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 text-xs font-medium text-zinc-800 dark:text-zinc-200 flex items-center gap-1.5 hover:bg-zinc-50 dark:hover:bg-zinc-800"
        >
          <StickyNoteIcon className="w-3.5 h-3.5" />
          <span>{t("addNote")}</span>
        </button>
      </div>

      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onAutoLayout}
          className="h-8 px-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 text-xs font-medium text-zinc-800 dark:text-zinc-200 flex items-center gap-1.5 hover:bg-zinc-50 dark:hover:bg-zinc-800"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>{t("autoLayout")}</span>
        </button>
      </div>
    </div>
  );
}
