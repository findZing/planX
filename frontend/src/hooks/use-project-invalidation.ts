"use client";

import { useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/query-keys";

/**
 * Provide memoized TanStack Query invalidation helpers scoped to a Project.
 *
 * @param projectId Owning Project UUID.
 * @returns Helper callbacks to invalidate project-wide caches consistently.
 */
export function useProjectInvalidation(projectId: string) {
  const queryClient = useQueryClient();

  const invalidateProject = useCallback(
    (nodeId?: string) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.whiteboard(projectId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.calendarProject(projectId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
      if (nodeId) {
        queryClient.invalidateQueries({ queryKey: queryKeys.nodePlan(nodeId) });
      } else {
        queryClient.invalidateQueries({ queryKey: queryKeys.nodePlans() });
      }
    },
    [projectId, queryClient]
  );

  return { invalidateProject };
}
