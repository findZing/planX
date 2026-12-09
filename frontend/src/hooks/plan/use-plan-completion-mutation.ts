"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";

interface UsePlanCompletionMutationOptions {
  projectId: string;
  nodeId: string | null;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutation for marking a Node Plan completed or reopened.
 *
 * @param options Project/node scope and optional error handler.
 * @returns Plan completion mutation handle.
 */
export function usePlanCompletionMutation({
  projectId,
  nodeId,
  onError,
}: UsePlanCompletionMutationOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  return useMutation({
    mutationFn: ({ isCompleted }: { isCompleted: boolean }) =>
      apiClient.setNodeCompletion(nodeId!, { is_completed: isCompleted, force: true }),
    onSuccess: () => invalidateProject(nodeId ?? undefined),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update plan completion")),
  });
}
