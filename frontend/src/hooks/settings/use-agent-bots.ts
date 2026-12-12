"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type { CreateAgentBotPayload } from "@/types/api-payloads";

interface UseAgentBotsOptions {
  onCreated?: () => void;
  onError?: (message: string) => void;
}

/**
 * Custom hook managing CRUD queries and mutations for dedicated AI Agent Bot accounts.
 *
 * @param options Optional callbacks invoked on successful creation or mutation errors.
 * @returns Owned agent bots, loading/error states, and create/toggle/delete mutations.
 */
export function useAgentBots({ onCreated, onError }: UseAgentBotsOptions = {}) {
  const queryClient = useQueryClient();

  const botsQuery = useQuery({
    queryKey: queryKeys.agentBots(),
    queryFn: apiClient.listAgentBots,
  });

  const createBot = useMutation({
    mutationFn: (payload: CreateAgentBotPayload) => apiClient.createAgentBot(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.agentBots() });
      onCreated?.();
    },
    onError: (err) => {
      console.error("Failed to create AI Agent Bot:", err);
      onError?.(getErrorMessage(err, "Failed to create AI Agent Bot"));
    },
  });

  const toggleBotActive = useMutation({
    mutationFn: ({ id, isActive }: { id: string; isActive: boolean }) =>
      apiClient.updateAgentBot(id, { is_active: isActive }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.agentBots() });
    },
    onError: (err) => {
      console.error("Failed to update AI Agent Bot:", err);
      onError?.(getErrorMessage(err, "Failed to update AI Agent Bot"));
    },
  });

  const deleteBot = useMutation({
    mutationFn: (id: string) => apiClient.deleteAgentBot(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.agentBots() });
      queryClient.invalidateQueries({ queryKey: queryKeys.mcpTokens() });
    },
    onError: (err) => {
      console.error("Failed to delete AI Agent Bot:", err);
      onError?.(getErrorMessage(err, "Failed to delete AI Agent Bot"));
    },
  });

  const queryError = botsQuery.error
    ? getErrorMessage(botsQuery.error, "Failed to load AI Agent Bots")
    : null;

  return {
    bots: botsQuery.data ?? [],
    isLoading: botsQuery.isLoading,
    queryError,
    createBot,
    toggleBotActive,
    deleteBot,
  };
}
