"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";

interface UseColumnMutationsOptions {
  projectId: string;
  nodeId: string | null;
  onDeleted?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for creating, renaming, reordering, and deleting Kanban columns.
 *
 * @param options Project/node scope and callbacks.
 * @returns Column mutation handles with unified cache invalidation and error reporting.
 */
export function useColumnMutations({
  projectId,
  nodeId,
  onDeleted,
  onError,
}: UseColumnMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const addColumn = useMutation({
    mutationFn: (name: string) => apiClient.createColumn(nodeId!, name),
    onSuccess: () => invalidateProject(nodeId ?? undefined),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to create column")),
  });

  const renameColumn = useMutation({
    mutationFn: ({ id, name }: { id: string; name: string }) =>
      apiClient.updateColumn(id, name),
    onSuccess: () => invalidateProject(nodeId ?? undefined),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to rename column")),
  });

  const reorderColumns = useMutation({
    mutationFn: (columnIds: string[]) => apiClient.reorderColumns(nodeId!, columnIds),
    onSuccess: () => invalidateProject(nodeId ?? undefined),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to reorder columns")),
  });

  const deleteColumn = useMutation({
    mutationFn: ({ colId, targetId }: { colId: string; targetId?: string }) =>
      apiClient.deleteColumn(colId, targetId),
    onSuccess: () => {
      invalidateProject(nodeId ?? undefined);
      onDeleted?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete column")),
  });

  return { addColumn, renameColumn, reorderColumns, deleteColumn };
}
