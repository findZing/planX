"use client";

import React, { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { InspectorPanel } from "@/components/ui/inspector-panel";
import { MarkdownEditor } from "@/components/ui/markdown-editor";
import { NOTE_SWATCHES } from "@/components/whiteboard/whiteboard-constants";
import type { UpdateNotePayload } from "@/types/api-payloads";
import type { WhiteboardNote } from "@/types/planx";

interface NoteInspectorProps {
  projectId: string;
  note: WhiteboardNote;
  errorMsg: string | null;
  onDismissError: () => void;
  onClose: () => void;
  onUpdate: (payload: UpdateNotePayload) => void;
  onDelete: () => void;
}

/**
 * Right-panel inspector for editing a sticky note's color and Markdown + Image content.
 *
 * @param props Project ID, selected note, error state, and mutation callbacks.
 */
export function NoteInspector({
  projectId,
  note,
  errorMsg,
  onDismissError,
  onClose,
  onUpdate,
  onDelete,
}: NoteInspectorProps) {
  const [contentDraft, setContentDraft] = useState(note.content);

  useEffect(() => {
    setContentDraft(note.content);
  }, [note.id, note.content]);

  return (
    <InspectorPanel
      title={
        <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          Sticky Note (MD + Image)
        </span>
      }
      onClose={onClose}
    >
      <ErrorBanner message={errorMsg} onDismiss={onDismissError} />

      <div className="flex items-center gap-2">
        {NOTE_SWATCHES.map(([cKey, bg]) => (
          <button
            key={cKey}
            type="button"
            onClick={() => onUpdate({ color: cKey })}
            className={`w-5 h-5 rounded-full ${bg} ${
              note.color === cKey ? "ring-2 ring-zinc-950" : ""
            }`}
            aria-label={cKey}
          />
        ))}
      </div>

      <MarkdownEditor
        projectId={projectId}
        value={contentDraft}
        onChange={setContentDraft}
        onBlurSave={(val) => onUpdate({ content: val })}
        minRows={6}
      />

      <button
        type="button"
        onClick={onDelete}
        className="h-8 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs text-red-600 flex items-center justify-center gap-1.5"
      >
        <Trash2 className="w-3.5 h-3.5" />
        <span>Delete Note</span>
      </button>
    </InspectorPanel>
  );
}
