"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";
import type { UpdateWorkItemPayload } from "@/types/api-payloads";
import type { WorkItem } from "@/types/planx";

const APPEND_POSITION = 999;

interface UseWorkItemMutationsOptions {
  projectId: string;
  nodeId?: string | null;
  onCreated?: (item: WorkItem) => void;
  onUpdated?: () => void;
  onDeleted?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for creating, updating, moving, and deleting WorkItems.
 *
 * @param options Project/node scope and lifecycle callbacks.
 * @returns Grouped WorkItem mutation handles with unified cache invalidation and error reporting.
 */
export function useWorkItemMutations({
  projectId,
  nodeId,
  onCreated,
  onUpdated,
  onDeleted,
  onError,
}: UseWorkItemMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const createWorkItem = useMutation({
    mutationFn: ({ columnId, title }: { columnId: string; title: string }) =>
      apiClient.createWorkItem(nodeId!, { title, column_id: columnId }),
    onSuccess: (created) => {
      invalidateProject(nodeId ?? undefined);
      onCreated?.(created);
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to create task")),
  });

  const updateWorkItem = useMutation({
    mutationFn: ({
      workItemId,
      payload,
    }: {
      workItemId: string;
      payload: UpdateWorkItemPayload;
    }) => apiClient.updateWorkItem(workItemId, payload),
    onSuccess: () => {
      invalidateProject(nodeId ?? undefined);
      onUpdated?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Update failed")),
  });

  const moveWorkItem = useMutation({
    mutationFn: ({
      itemId,
      targetColumnId,
    }: {
      itemId: string;
      targetColumnId: string;
    }) =>
      apiClient.moveWorkItem(itemId, {
        target_column_id: targetColumnId,
        position: APPEND_POSITION,
      }),
    onSuccess: () => invalidateProject(nodeId ?? undefined),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to move task")),
  });

  const deleteWorkItem = useMutation({
    mutationFn: (workItemId: string) => apiClient.deleteWorkItem(workItemId),
    onSuccess: () => {
      invalidateProject(nodeId ?? undefined);
      onDeleted?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete task")),
  });

  return { createWorkItem, updateWorkItem, moveWorkItem, deleteWorkItem };
}
