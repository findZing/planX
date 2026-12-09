"use client";

import React from "react";
import type { Node, NodeProps } from "@xyflow/react";
import { StickyNote as StickyNoteIcon } from "lucide-react";
import { MarkdownContent } from "@/components/ui/markdown-content";
import { NOTE_BG_COLORS } from "@/components/whiteboard/whiteboard-constants";
import type { WhiteboardNote } from "@/types/planx";

export type StickyNoteNodeData = {
  note: WhiteboardNote;
};

/**
 * Custom React Flow node displaying a freeform Markdown + Image sticky note.
 *
 * @param props React Flow node props containing the WhiteboardNote model.
 */
export const StickyNoteNodeView = React.memo(function StickyNoteNodeView({
  data,
  selected,
}: NodeProps<Node<StickyNoteNodeData>>) {
  const { note } = data;

  return (
    <div
      className={`w-[250px] min-h-[120px] rounded-xl border p-3.5 shadow-sm flex flex-col gap-1.5 ${
        NOTE_BG_COLORS[note.color] || NOTE_BG_COLORS.warm_yellow
      } ${selected ? "ring-2 ring-zinc-950 dark:ring-zinc-50" : ""}`}
    >
      <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-zinc-500">
        <span>Sticky Note</span>
        <StickyNoteIcon className="w-3 h-3" />
      </div>
      <div className="planx-markdown text-xs">
        {note.content.trim() ? (
          <MarkdownContent
            content={note.content}
            imageClassName="max-h-32 object-contain rounded border border-zinc-200 dark:border-zinc-700"
          />
        ) : (
          <span className="italic text-zinc-400">
            Click to edit Markdown / paste image...
          </span>
        )}
      </div>
    </div>
  );
});
