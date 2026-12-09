"use client";

import React, { useEffect, useState } from "react";
import { ArrowRight, MessageSquare, Trash2 } from "lucide-react";
import { CommentThread } from "@/components/comments/comment-thread";
import { DateRangeFields } from "@/components/ui/date-range-fields";
import { ErrorBanner } from "@/components/ui/error-banner";
import { InspectorPanel } from "@/components/ui/inspector-panel";
import { MarkdownEditor } from "@/components/ui/markdown-editor";
import { SegmentedTabs } from "@/components/ui/segmented-tabs";
import {
  ACCENT_SWATCHES,
  NODE_SHAPES,
} from "@/components/whiteboard/whiteboard-constants";
import { useT } from "@/hooks/use-t";
import type { UpdateNodePayload } from "@/types/api-payloads";
import type { Project, WhiteboardNode } from "@/types/planx";

interface NodeInspectorProps {
  project: Project;
  node: WhiteboardNode;
  errorMsg: string | null;
  onDismissError: () => void;
  onClose: () => void;
  onOpenPlan: (nodeId: string) => void;
  onUpdate: (payload: UpdateNodePayload) => void;
  onDelete: () => void;
}

/**
 * Right-panel inspector for editing a WhiteboardNode's properties, timeline, description, and comments.
 *
 * @param props Owning project, selected node, error state, and mutation callbacks.
 */
export function NodeInspector({
  project,
  node,
  errorMsg,
  onDismissError,
  onClose,
  onOpenPlan,
  onUpdate,
  onDelete,
}: NodeInspectorProps) {
  const t = useT();
  const [tab, setTab] = useState<"details" | "comments">("details");
  const [descDraft, setDescDraft] = useState(node.description);

  useEffect(() => {
    setDescDraft(node.description);
    setTab("details");
  }, [node.id, node.description]);

  return (
    <InspectorPanel
      title={
        <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          Node Properties
        </span>
      }
      onClose={onClose}
    >
      <ErrorBanner message={errorMsg} onDismiss={onDismissError} />

      <SegmentedTabs
        value={tab}
        onChange={setTab}
        items={[
          { id: "details", label: t("details") },
          {
            id: "comments",
            label: (
              <>
                <MessageSquare className="w-3 h-3" />
                <span>
                  {t("comments")} ({node.comment_count})
                </span>
              </>
            ),
          },
        ]}
      />

      {tab === "comments" ? (
        <div className="flex-1 min-h-[420px]">
          <CommentThread
            projectId={project.id}
            targetType="whiteboard_node"
            targetId={node.id}
          />
        </div>
      ) : (
        <div className="flex flex-col gap-4 flex-1">
          <button
            type="button"
            onClick={() => onOpenPlan(node.id)}
            className="h-9 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center justify-center gap-2"
          >
            <span>
              {t("openKanbanPlan")} ({node.done_tasks}/{node.total_tasks})
            </span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-semibold text-zinc-500">Title</label>
            <input
              type="text"
              defaultValue={node.title}
              key={node.id}
              onBlur={(e) => {
                if (e.target.value.trim() && e.target.value !== node.title) {
                  onUpdate({ title: e.target.value.trim() });
                }
              }}
              className="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-semibold text-zinc-950 dark:text-zinc-50"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-zinc-500">Shape</label>
            <div className="grid grid-cols-4 gap-1.5">
              {NODE_SHAPES.map((sh) => (
                <button
                  key={sh}
                  type="button"
                  onClick={() => onUpdate({ shape: sh })}
                  className={`h-7 rounded-md text-[11px] font-medium capitalize border ${
                    node.shape === sh
                      ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950 border-zinc-950"
                      : "bg-zinc-50 dark:bg-zinc-900 text-zinc-600 dark:text-zinc-400 border-zinc-200 dark:border-zinc-800"
                  }`}
                >
                  {sh}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-zinc-500">
              Accent Color
            </label>
            <div className="flex items-center gap-2">
              {ACCENT_SWATCHES.map(([colorKey, bg]) => (
                <button
                  key={colorKey}
                  type="button"
                  onClick={() => onUpdate({ color: colorKey })}
                  className={`w-5 h-5 rounded-full ${bg} ${
                    node.color === colorKey
                      ? "ring-2 ring-offset-2 ring-zinc-950 dark:ring-zinc-100"
                      : ""
                  }`}
                  aria-label={colorKey}
                />
              ))}
            </div>
          </div>

          <div className="p-3 rounded-lg bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
            <span className="text-[11px] font-bold text-zinc-900 dark:text-zinc-100">
              {t("stageTimeline")}
            </span>
            <DateRangeFields
              startLabel={t("startDate")}
              endLabel={t("endDate")}
              startValue={node.start_date}
              endValue={node.end_date}
              minDate={project.start_date}
              maxDate={project.end_date}
              onStartChange={(val) =>
                onUpdate(val ? { start_date: val } : { clear_start_date: true })
              }
              onEndChange={(val) =>
                onUpdate(val ? { end_date: val } : { clear_end_date: true })
              }
            />
            {(project.start_date || project.end_date) && (
              <span className="text-[10px] text-zinc-500">
                Project window: {project.start_date || "…"} – {project.end_date || "…"}
              </span>
            )}
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-semibold text-zinc-500">
              {t("descriptionMd")}
            </label>
            <MarkdownEditor
              projectId={project.id}
              value={descDraft}
              onChange={setDescDraft}
              onBlurSave={(val) => onUpdate({ description: val })}
            />
          </div>

          <button
            type="button"
            onClick={() => {
              if (
                window.confirm(
                  `Delete node "${node.title}" and its ${node.total_tasks} task(s)?`
                )
              ) {
                onDelete();
              }
            }}
            className="mt-auto h-8 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs font-medium text-zinc-600 dark:text-zinc-400 hover:text-red-600 flex items-center justify-center gap-1.5"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>{t("deleteNode")}</span>
          </button>
        </div>
      )}
    </InspectorPanel>
  );
}
