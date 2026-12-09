"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";
import type { CreateEdgePayload, UpdateEdgePayload } from "@/types/api-payloads";

interface UseEdgeMutationsOptions {
  projectId: string;
  onDeleted?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for WhiteboardEdge CRUD operations.
 *
 * @param options Project scope and lifecycle/error callbacks.
 * @returns Edge create, update, and delete mutation handles.
 */
export function useEdgeMutations({
  projectId,
  onDeleted,
  onError,
}: UseEdgeMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const createEdge = useMutation({
    mutationFn: (payload: CreateEdgePayload) => apiClient.createEdge(projectId, payload),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to connect nodes")),
  });

  const updateEdge = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateEdgePayload }) =>
      apiClient.updateEdge(id, payload),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update edge")),
  });

  const deleteEdge = useMutation({
    mutationFn: (id: string) => apiClient.deleteEdge(id),
    onSuccess: () => {
      invalidateProject();
      onDeleted?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete edge")),
  });

  return { createEdge, updateEdge, deleteEdge };
}
