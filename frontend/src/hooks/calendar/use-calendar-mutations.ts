"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";

interface UseCalendarMutationsOptions {
  projectId: string;
  onQuickAdded?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for Calendar Day quick-add, daily completion toggle, and recurrence pause/resume.
 *
 * @param options Project scope and success/error callbacks.
 * @returns Calendar mutation handles with unified cache invalidation and error reporting.
 */
export function useCalendarMutations({
  projectId,
  onQuickAdded,
  onError,
}: UseCalendarMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const quickAdd = useMutation({
    mutationFn: ({
      nodeId,
      title,
      dayIso,
      isDaily,
    }: {
      nodeId: string;
      title: string;
      dayIso: string;
      isDaily: boolean;
    }) =>
      apiClient.createWorkItem(nodeId, {
        title,
        start_date: dayIso,
        due_date: isDaily ? null : dayIso,
        is_recurring_daily: isDaily,
      }),
    onSuccess: () => {
      invalidateProject();
      onQuickAdded?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to add work item")),
  });

  const toggleDailyLog = useMutation({
    mutationFn: ({
      itemId,
      logDate,
      isCompleted,
    }: {
      itemId: string;
      logDate: string;
      isCompleted: boolean;
    }) => apiClient.toggleDailyLog(itemId, { log_date: logDate, is_completed: isCompleted }),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update daily log")),
  });

  const togglePause = useMutation({
    mutationFn: ({ itemId, paused }: { itemId: string; paused: boolean }) =>
      apiClient.updateWorkItem(itemId, { recurrence_status: paused ? "paused" : "active" }),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to toggle recurrence pause")),
  });

  return { quickAdd, toggleDailyLog, togglePause };
}
