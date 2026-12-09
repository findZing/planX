"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";
import type { NodePositionPayload, UpdateProjectPayload } from "@/types/api-payloads";

interface UseCanvasMutationsOptions {
  projectId: string;
  onProjectUpdated?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for canvas-level operations (batch drag positions, auto-layout, project overview).
 *
 * @param options Project scope and lifecycle/error callbacks.
 * @returns Canvas mutation handles with unified cache invalidation and error reporting.
 */
export function useCanvasMutations({
  projectId,
  onProjectUpdated,
  onError,
}: UseCanvasMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const savePositions = useMutation({
    mutationFn: (positions: NodePositionPayload[]) =>
      apiClient.batchUpdatePositions(projectId, positions),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to save node position")),
  });

  const autoLayout = useMutation({
    mutationFn: (direction: "LR" | "TB" = "LR") =>
      apiClient.autoLayoutWhiteboard(projectId, direction),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to auto-layout canvas")),
  });

  const updateProject = useMutation({
    mutationFn: (payload: UpdateProjectPayload) =>
      apiClient.updateProject(projectId, payload),
    onSuccess: () => {
      invalidateProject();
      onProjectUpdated?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update project")),
  });

  return { savePositions, autoLayout, updateProject };
}
