"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MessageSquare, Trash2 } from "lucide-react";
import { CommentThread } from "@/components/comments/comment-thread";
import { WorkItemLabels } from "@/components/plan/work-item-labels";
import { WorkItemRecurringCard } from "@/components/plan/work-item-recurring-card";
import { WorkItemSubtasks } from "@/components/plan/work-item-subtasks";
import { DateRangeFields } from "@/components/ui/date-range-fields";
import { ErrorBanner } from "@/components/ui/error-banner";
import { InspectorPanel } from "@/components/ui/inspector-panel";
import { MarkdownEditor } from "@/components/ui/markdown-editor";
import { PrioritySelect } from "@/components/ui/priority-select";
import { SegmentedTabs } from "@/components/ui/segmented-tabs";
import { useSubtaskMutations } from "@/hooks/plan/use-subtask-mutations";
import { useWorkItemMutations } from "@/hooks/plan/use-work-item-mutations";
import { useT } from "@/hooks/use-t";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type {
  KanbanColumn,
  Project,
  WhiteboardNode,
  WorkItem,
  WorkItemPriority,
} from "@/types/planx";

interface WorkItemInspectorProps {
  project: Project;
  node?: WhiteboardNode;
  columns?: KanbanColumn[];
  item: WorkItem;
  onClose: () => void;
  onDeleted?: () => void;
  onJumpToPlan?: (nodeId: string) => void;
}

/**
 * Contextual Right Panel inspector for a WorkItem (shared by Plan Kanban and Calendar Day View).
 *
 * @param props Active WorkItem, parent Node/Project bounds, and action callbacks.
 */
export function WorkItemInspector({
  project,
  node,
  columns = [],
  item,
  onClose,
  onDeleted,
  onJumpToPlan,
}: WorkItemInspectorProps) {
  const t = useT();
  const [tab, setTab] = useState<"details" | "comments">("details");
  const [descDraft, setDescDraft] = useState(item.description);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setDescDraft(item.description);
    setErrorMsg(null);
  }, [item.id, item.description]);

  const minDate = node?.start_date || project.start_date || undefined;
  const maxDate = node?.end_date || project.end_date || undefined;

  const { updateWorkItem, deleteWorkItem } = useWorkItemMutations({
    projectId: project.id,
    nodeId: node?.id,
    onUpdated: () => setErrorMsg(null),
    onDeleted,
    onError: setErrorMsg,
  });

  const { addSubtask, toggleSubtask, deleteSubtask } = useSubtaskMutations({
    projectId: project.id,
    workItemId: item.id,
    onAdded: () => setErrorMsg(null),
    onError: setErrorMsg,
  });

  const { data: members = [] } = useQuery({
    queryKey: queryKeys.projectMembers(project.id),
    queryFn: () => apiClient.listProjectMembers(project.id),
    enabled: Boolean(project.id),
  });

  return (
    <InspectorPanel
      title={
        <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          Work Item
        </span>
      }
      onClose={onClose}
    >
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
                  {t("comments")} ({item.comment_count})
                </span>
              </>
            ),
          },
        ]}
      />

      <ErrorBanner message={errorMsg} onDismiss={() => setErrorMsg(null)} />

      {tab === "comments" ? (
        <div className="flex-1 min-h-[420px]">
          <CommentThread projectId={project.id} targetType="work_item" targetId={item.id} />
        </div>
      ) : (
        <div className="flex flex-col gap-3.5 flex-1">
          <input
            type="text"
            defaultValue={item.title}
            key={item.id}
            onBlur={(e) => {
              if (e.target.value.trim() && e.target.value !== item.title) {
                updateWorkItem.mutate({
                  workItemId: item.id,
                  payload: { title: e.target.value.trim() },
                });
              }
            }}
            className="text-sm font-bold text-zinc-950 dark:text-zinc-50 bg-transparent border-b border-transparent focus:border-zinc-300 dark:focus:border-zinc-700 pb-1 focus:outline-none"
          />

          <WorkItemRecurringCard
            isRecurringDaily={item.is_recurring_daily}
            recurrenceStatus={item.recurrence_status}
            projectStatus={project.status}
            onToggleRecurring={(enabled) =>
              updateWorkItem.mutate({
                workItemId: item.id,
                payload: { is_recurring_daily: enabled, recurrence_status: "active" },
              })
            }
            onTogglePause={(nextStatus) =>
              updateWorkItem.mutate({
                workItemId: item.id,
                payload: { recurrence_status: nextStatus },
              })
            }
          />

          <div className="grid grid-cols-2 gap-2">
            {columns.length > 0 && (
              <div className="flex flex-col gap-1">
                <span className="text-[10px] font-semibold text-zinc-500">
                  {t("column")}
                </span>
                <select
                  value={item.column_id}
                  onChange={(e) =>
                    updateWorkItem.mutate({
                      workItemId: item.id,
                      payload: { column_id: e.target.value },
                    })
                  }
                  className="h-8 px-2 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-medium"
                >
                  {columns.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="flex flex-col gap-1">
              <span className="text-[10px] font-semibold text-zinc-500">
                {t("priority")}
              </span>
              <PrioritySelect
                value={item.priority}
                onChange={(next) =>
                  updateWorkItem.mutate({
                    workItemId: item.id,
                    payload: { priority: next as WorkItemPriority },
                  })
                }
                className="h-8 px-2 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-medium capitalize"
              />
            </div>
          </div>

          <div className="flex flex-col gap-1">
            <span className="text-[10px] font-semibold text-zinc-500">
              {t("assignee")}
            </span>
            <select
              value={item.assignee_id || ""}
              onChange={(e) => {
                const nextId = e.target.value;
                updateWorkItem.mutate({
                  workItemId: item.id,
                  payload: nextId ? { assignee_id: nextId } : { clear_assignee: true },
                });
              }}
              className="h-8 px-2 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs font-medium"
            >
              <option value="">{t("unassigned")}</option>
              {members.map((m) => (
                <option key={m.user_id} value={m.user_id}>
                  {m.user.display_name} (@{m.user.username})
                  {m.user.actor_type === "agent" ? " · Bot" : ""}
                </option>
              ))}
            </select>
          </div>

          <div className="p-3 rounded-lg bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
            <span className="text-[11px] font-bold text-zinc-900 dark:text-zinc-100">
              Schedule
            </span>
            <DateRangeFields
              startLabel={t("startDate")}
              endLabel={t("dueDate")}
              startValue={item.start_date}
              endValue={item.due_date}
              minDate={minDate}
              maxDate={maxDate}
              onStartChange={(val) =>
                updateWorkItem.mutate({
                  workItemId: item.id,
                  payload: val ? { start_date: val } : { clear_start_date: true },
                })
              }
              onEndChange={(val) =>
                updateWorkItem.mutate({
                  workItemId: item.id,
                  payload: val ? { due_date: val } : { clear_due_date: true },
                })
              }
            />
            {(minDate || maxDate) && (
              <span className="text-[10px] text-zinc-500">
                Allowed window: {minDate || "…"} – {maxDate || "…"}
              </span>
            )}
          </div>

          <WorkItemLabels
            labels={item.labels}
            onChange={(nextLabels) =>
              updateWorkItem.mutate({
                workItemId: item.id,
                payload: { labels: nextLabels },
              })
            }
          />

          <WorkItemSubtasks
            subtasks={item.subtasks}
            onAdd={(title) => addSubtask.mutate(title)}
            onToggle={(id, is_completed) => toggleSubtask.mutate({ id, is_completed })}
            onDelete={(id) => deleteSubtask.mutate(id)}
          />

          <div className="flex flex-col gap-1.5">
            <span className="text-[11px] font-semibold text-zinc-500">
              {t("descriptionMd")}
            </span>
            <MarkdownEditor
              projectId={project.id}
              value={descDraft}
              onChange={setDescDraft}
              onBlurSave={(val) =>
                updateWorkItem.mutate({
                  workItemId: item.id,
                  payload: { description: val },
                })
              }
            />
          </div>

          {onJumpToPlan && (
            <button
              type="button"
              onClick={() => onJumpToPlan(item.node_id)}
              className="h-8 rounded-lg bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs font-semibold text-zinc-900 dark:text-zinc-100"
            >
              {t("openKanbanPlan")} →
            </button>
          )}

          <button
            type="button"
            onClick={() => {
              if (window.confirm(`Delete "${item.title}"?`)) {
                deleteWorkItem.mutate(item.id);
              }
            }}
            className="mt-auto h-8 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs font-medium text-zinc-500 hover:text-red-600 flex items-center justify-center gap-1.5"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>{t("deleteWorkItem")}</span>
          </button>
        </div>
      )}
    </InspectorPanel>
  );
}
