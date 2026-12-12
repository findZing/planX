"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type { CreateMcpTokenPayload } from "@/types/api-payloads";
import type { McpTokenCreated } from "@/types/planx";

interface UseMcpTokensOptions {
  onCreated?: (token: McpTokenCreated) => void;
  onError?: (message: string) => void;
}

/**
 * Custom hook encapsulating MCP token queries, agent bot/project lookup, creation, and revocation.
 *
 * @param options Optional callbacks invoked on token creation or mutation error.
 * @returns Token list, auxiliary bots/projects, loading/error states, and mutation handlers.
 */
export function useMcpTokens({ onCreated, onError }: UseMcpTokensOptions = {}) {
  const queryClient = useQueryClient();

  const tokensQuery = useQuery({
    queryKey: queryKeys.mcpTokens(),
    queryFn: apiClient.listMcpTokens,
  });

  const botsQuery = useQuery({
    queryKey: queryKeys.agentBots(),
    queryFn: apiClient.listAgentBots,
  });

  const projectsQuery = useQuery({
    queryKey: queryKeys.projectsList("all", "", "name"),
    queryFn: () => apiClient.listProjects({ sort_by: "name" }),
  });

  const createToken = useMutation({
    mutationFn: (payload: CreateMcpTokenPayload) => apiClient.createMcpToken(payload),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.mcpTokens() });
      onCreated?.(created);
    },
    onError: (err) => {
      console.error("Failed to create MCP token:", err);
      onError?.(getErrorMessage(err, "Failed to create MCP token"));
    },
  });

  const revokeToken = useMutation({
    mutationFn: (tokenId: string) => apiClient.revokeMcpToken(tokenId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.mcpTokens() });
    },
    onError: (err) => {
      console.error("Failed to revoke MCP token:", err);
      onError?.(getErrorMessage(err, "Failed to revoke MCP token"));
    },
  });

  const queryError = tokensQuery.error
    ? getErrorMessage(tokensQuery.error, "Failed to load MCP tokens")
    : botsQuery.error
      ? getErrorMessage(botsQuery.error, "Failed to load AI Agent Bots")
      : projectsQuery.error
        ? getErrorMessage(projectsQuery.error, "Failed to load accessible projects")
        : null;

  return {
    tokens: tokensQuery.data ?? [],
    bots: botsQuery.data ?? [],
    projects: projectsQuery.data ?? [],
    isLoading: tokensQuery.isLoading,
    queryError,
    createToken,
    revokeToken,
  };
}
