"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";
import type { CreateNodePayload, UpdateNodePayload } from "@/types/api-payloads";
import type { WhiteboardNode } from "@/types/planx";

interface UseNodeMutationsOptions {
  projectId: string;
  onCreated?: (node: WhiteboardNode) => void;
  onUpdated?: () => void;
  onDeleted?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for WhiteboardNode CRUD operations.
 *
 * @param options Project scope and lifecycle/error callbacks.
 * @returns Node create, update, and delete mutation handles.
 */
export function useNodeMutations({
  projectId,
  onCreated,
  onUpdated,
  onDeleted,
  onError,
}: UseNodeMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const createNode = useMutation({
    mutationFn: (payload: CreateNodePayload) => apiClient.createNode(projectId, payload),
    onSuccess: (created) => {
      invalidateProject();
      onCreated?.(created);
    },
    onError: (err) => onError?.(getErrorMessage(err, "Error creating node")),
  });

  const updateNode = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateNodePayload }) =>
      apiClient.updateNode(id, payload),
    onSuccess: () => {
      invalidateProject();
      onUpdated?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update node")),
  });

  const deleteNode = useMutation({
    mutationFn: (id: string) => apiClient.deleteNode(id),
    onSuccess: () => {
      invalidateProject();
      onDeleted?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete node")),
  });

  return { createNode, updateNode, deleteNode };
}
