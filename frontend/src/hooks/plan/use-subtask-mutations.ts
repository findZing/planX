"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";

interface UseSubtaskMutationsOptions {
  projectId: string;
  workItemId: string;
  onAdded?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for adding, toggling, and deleting checklist subtasks on a WorkItem.
 *
 * @param options Project scope, parent WorkItem ID, and callbacks.
 * @returns Subtask mutation handles with unified cache invalidation and error reporting.
 */
export function useSubtaskMutations({
  projectId,
  workItemId,
  onAdded,
  onError,
}: UseSubtaskMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const addSubtask = useMutation({
    mutationFn: (title: string) => apiClient.createSubtask(workItemId, title),
    onSuccess: () => {
      invalidateProject();
      onAdded?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to add subtask")),
  });

  const toggleSubtask = useMutation({
    mutationFn: ({ id, is_completed }: { id: string; is_completed: boolean }) =>
      apiClient.updateSubtask(id, { is_completed }),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update subtask")),
  });

  const deleteSubtask = useMutation({
    mutationFn: (id: string) => apiClient.deleteSubtask(id),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete subtask")),
  });

  return { addSubtask, toggleSubtask, deleteSubtask };
}
