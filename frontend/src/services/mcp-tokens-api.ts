/**
 * REST API client methods for Scoped MCP Bearer Tokens (PAT & Agent API Keys).
 */

import { request } from "@/services/http-client";
import type { CreateMcpTokenPayload } from "@/types/api-payloads";
import type { McpToken, McpTokenCreated } from "@/types/planx";

export const mcpTokensApi = {
  /**
   * List all MCP Bearer tokens owned by the authenticated user.
   *
   * @returns List of McpToken metadata records.
   */
  listMcpTokens: () => request<McpToken[]>("/api/v1/mcp-tokens"),

  /**
   * Mint a new Scoped PAT or AI Agent Bot MCP Bearer token (raw secret returned once).
   *
   * @param payload Token name, optional actor_user_id, scopes, project_ids, and expiry.
   * @returns McpTokenCreated payload including raw_token and client_config JSON.
   */
  createMcpToken: (payload: CreateMcpTokenPayload) =>
    request<McpTokenCreated>("/api/v1/mcp-tokens", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Immediately revoke an owned MCP Bearer token.
   *
   * @param tokenId Target McpToken UUID.
   * @returns Promise resolving when revocation succeeds.
   */
  revokeMcpToken: (tokenId: string) =>
    request<void>(`/api/v1/mcp-tokens/${tokenId}`, {
      method: "DELETE",
    }),
};
