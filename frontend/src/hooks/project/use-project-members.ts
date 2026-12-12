"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type { AddProjectMemberPayload } from "@/types/api-payloads";
import type { ProjectRole } from "@/types/planx";

interface UseProjectMembersOptions {
  projectId: string;
  enabled: boolean;
  canManage: boolean;
  onMutated?: () => void;
  onError?: (message: string) => void;
}

/**
 * Custom hook encapsulating Project membership queries, owned bot lookups, and RBAC mutations.
 *
 * @param options Project scope, enabled flag, management capability, and lifecycle callbacks.
 * @returns Members list, owned agent bots, loading/error states, and add/update/remove mutations.
 */
export function useProjectMembers({
  projectId,
  enabled,
  canManage,
  onMutated,
  onError,
}: UseProjectMembersOptions) {
  const queryClient = useQueryClient();

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.projectMembers(projectId) });
    queryClient.invalidateQueries({ queryKey: queryKeys.whiteboard(projectId) });
    queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
  };

  const membersQuery = useQuery({
    queryKey: queryKeys.projectMembers(projectId),
    queryFn: () => apiClient.listProjectMembers(projectId),
    enabled,
  });

  const botsQuery = useQuery({
    queryKey: queryKeys.agentBots(),
    queryFn: apiClient.listAgentBots,
    enabled: enabled && canManage,
  });

  const addMember = useMutation({
    mutationFn: (payload: AddProjectMemberPayload) =>
      apiClient.addProjectMember(projectId, payload),
    onSuccess: () => {
      invalidate();
      onMutated?.();
    },
    onError: (err) => {
      console.error("Failed to add project member:", err);
      onError?.(getErrorMessage(err, "Failed to add member"));
    },
  });

  const updateMemberRole = useMutation({
    mutationFn: ({ userId, nextRole }: { userId: string; nextRole: ProjectRole }) =>
      apiClient.updateProjectMember(projectId, userId, { role: nextRole }),
    onSuccess: () => {
      invalidate();
      onMutated?.();
    },
    onError: (err) => {
      console.error("Failed to update member role:", err);
      onError?.(getErrorMessage(err, "Failed to update role"));
    },
  });

  const removeMember = useMutation({
    mutationFn: (userId: string) => apiClient.removeProjectMember(projectId, userId),
    onSuccess: () => {
      invalidate();
      onMutated?.();
    },
    onError: (err) => {
      console.error("Failed to remove project member:", err);
      onError?.(getErrorMessage(err, "Failed to remove member"));
    },
  });

  const queryError = membersQuery.error
    ? getErrorMessage(membersQuery.error, "Failed to load project members")
    : null;

  return {
    members: membersQuery.data ?? [],
    agentBots: botsQuery.data ?? [],
    isLoading: membersQuery.isLoading,
    queryError,
    addMember,
    updateMemberRole,
    removeMember,
  };
}
