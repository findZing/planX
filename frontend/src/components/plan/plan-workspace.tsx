"use client";

import React, { useMemo, useState } from "react";
import {
  DndContext,
  PointerSensor,
  closestCorners,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { useQuery } from "@tanstack/react-query";
import { DeleteColumnModal } from "@/components/plan/delete-column-modal";
import { KanbanColumn } from "@/components/plan/kanban-column";
import { PlanHeader } from "@/components/plan/plan-header";
import { WorkItemInspector } from "@/components/plan/work-item-inspector";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useColumnMutations } from "@/hooks/plan/use-column-mutations";
import { usePlanCompletionMutation } from "@/hooks/plan/use-plan-completion-mutation";
import { useWorkItemMutations } from "@/hooks/plan/use-work-item-mutations";
import { useT } from "@/hooks/use-t";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import { useUiStore } from "@/stores/ui-store";
import type { KanbanColumn as KanbanColumnModel, WhiteboardNode } from "@/types/planx";

interface PlanWorkspaceProps {
  projectId: string;
  nodes: WhiteboardNode[];
  activeNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
  onCreateFirstNode: () => void;
}

/**
 * 1-1 Kanban Plan workspace per WhiteboardNode with DnD, locked Backlog/Done, and Node completion sync.
 *
 * @param props Project ID, available Nodes, currently active Node ID, and switcher callbacks.
 */
export function PlanWorkspace({
  projectId,
  nodes,
  activeNodeId,
  onSelectNode,
  onCreateFirstNode,
}: PlanWorkspaceProps) {
  const t = useT();
  const rightPanelOpen = useUiStore((s) => s.rightPanelOpen);
  const setRightPanelOpen = useUiStore((s) => s.setRightPanelOpen);

  const resolvedNodeId = activeNodeId || nodes[0]?.id || null;
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [deleteColModal, setDeleteColModal] = useState<KanbanColumnModel | null>(null);
  const [migrateTargetId, setMigrateTargetId] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } })
  );

  const { data: plan, isLoading } = useQuery({
    queryKey: resolvedNodeId ? queryKeys.nodePlan(resolvedNodeId) : queryKeys.nodePlans(),
    queryFn: () => apiClient.getNodePlan(resolvedNodeId!),
    enabled: Boolean(resolvedNodeId),
  });

  const { createWorkItem, moveWorkItem } = useWorkItemMutations({
    projectId,
    nodeId: resolvedNodeId,
    onCreated: (created) => {
      setErrorMsg(null);
      setSelectedItemId(created.id);
      setRightPanelOpen(true);
    },
    onError: setErrorMsg,
  });

  const { addColumn, renameColumn, reorderColumns, deleteColumn } = useColumnMutations({
    projectId,
    nodeId: resolvedNodeId,
    onDeleted: () => {
      setErrorMsg(null);
      setDeleteColModal(null);
    },
    onError: setErrorMsg,
  });

  const completePlanMut = usePlanCompletionMutation({
    projectId,
    nodeId: resolvedNodeId,
    onError: setErrorMsg,
  });

  const allItems = useMemo(
    () => (plan ? plan.columns.flatMap((c) => c.work_items) : []),
    [plan]
  );

  const customCols = useMemo(
    () => (plan ? plan.columns.filter((c) => c.system_role === "custom") : []),
    [plan]
  );

  const selectedItem = useMemo(
    () => allItems.find((w) => w.id === selectedItemId) || null,
    [allItems, selectedItemId]
  );

  if (!resolvedNodeId) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 p-8 text-center">
        <p className="text-sm font-semibold text-zinc-700 dark:text-zinc-300">
          {t("noNodesYet")}
        </p>
        <button
          type="button"
          onClick={onCreateFirstNode}
          className="h-9 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold"
        >
          + {t("createFirstNode")}
        </button>
      </div>
    );
  }

  if (isLoading || !plan) {
    return (
      <div className="flex-1 flex items-center justify-center text-xs text-zinc-400">
        Loading Plan...
      </div>
    );
  }

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over) return;
    const itemId = String(active.id);
    const targetColumnId = String(over.id);
    const currentItem = allItems.find((w) => w.id === itemId);
    if (!currentItem || currentItem.column_id === targetColumnId) return;
    moveWorkItem.mutate({ itemId, targetColumnId });
  };

  const handleToggleComplete = () => {
    if (!plan.node.is_plan_completed) {
      const openTasks = plan.columns
        .filter((c) => c.system_role !== "done")
        .reduce((acc, c) => acc + c.work_items.length, 0);
      if (openTasks > 0 && !window.confirm(t("confirmCompleteWithOpen"))) {
        return;
      }
      completePlanMut.mutate({ isCompleted: true });
    } else {
      completePlanMut.mutate({ isCompleted: false });
    }
  };

  const handleMoveMiddleCol = (colId: string, dir: -1 | 1) => {
    const ids = customCols.map((c) => c.id);
    const idx = ids.indexOf(colId);
    if (idx < 0) return;
    const swapIdx = idx + dir;
    if (swapIdx < 0 || swapIdx >= ids.length) return;
    const next = [...ids];
    [next[idx], next[swapIdx]] = [next[swapIdx], next[idx]];
    reorderColumns.mutate(next);
  };

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-1 flex flex-col overflow-hidden bg-zinc-50 dark:bg-zinc-950">
        <PlanHeader
          activeNode={plan.node}
          allNodes={plan.all_nodes}
          onSelectNode={(nodeId) => {
            setSelectedItemId(null);
            onSelectNode(nodeId);
          }}
          onAddColumn={() => {
            const name = window.prompt("New column name:");
            if (name?.trim()) addColumn.mutate(name.trim());
          }}
          onToggleComplete={handleToggleComplete}
        />

        {errorMsg && (
          <div className="px-5 pt-3">
            <ErrorBanner message={errorMsg} onDismiss={() => setErrorMsg(null)} />
          </div>
        )}

        <div className="flex-1 overflow-x-auto p-5">
          <DndContext
            sensors={sensors}
            collisionDetection={closestCorners}
            onDragEnd={handleDragEnd}
          >
            <div className="flex gap-3.5 h-full items-start">
              {plan.columns.map((col) => {
                const customIdx = customCols.findIndex((c) => c.id === col.id);
                return (
                  <KanbanColumn
                    key={col.id}
                    column={col}
                    canMoveLeft={customIdx > 0}
                    canMoveRight={customIdx >= 0 && customIdx < customCols.length - 1}
                    selectedItemId={selectedItemId}
                    onSelectItem={(item) => {
                      setSelectedItemId(item.id);
                      setRightPanelOpen(true);
                    }}
                    onAddTask={(title) =>
                      createWorkItem.mutate({ columnId: col.id, title })
                    }
                    onRename={(name) => renameColumn.mutate({ id: col.id, name })}
                    onMoveColumn={(dir) => handleMoveMiddleCol(col.id, dir)}
                    onRequestDelete={() => {
                      if (col.work_items.length === 0) {
                        deleteColumn.mutate({ colId: col.id });
                      } else {
                        const fallbackTarget = plan.columns.find((c) => c.id !== col.id);
                        setMigrateTargetId(fallbackTarget?.id || "");
                        setDeleteColModal(col);
                      }
                    }}
                  />
                );
              })}
            </div>
          </DndContext>
        </div>
      </div>

      {rightPanelOpen && selectedItem && (
        <WorkItemInspector
          project={plan.project}
          node={plan.node}
          columns={plan.columns}
          item={selectedItem}
          onClose={() => setSelectedItemId(null)}
          onDeleted={() => setSelectedItemId(null)}
        />
      )}

      <DeleteColumnModal
        column={deleteColModal}
        availableColumns={plan.columns}
        targetColumnId={migrateTargetId}
        onChangeTarget={setMigrateTargetId}
        onClose={() => setDeleteColModal(null)}
        onConfirm={() => {
          if (deleteColModal) {
            deleteColumn.mutate({
              colId: deleteColModal.id,
              targetId: migrateTargetId,
            });
          }
        }}
      />
    </div>
  );
}
