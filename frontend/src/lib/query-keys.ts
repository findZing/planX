/**
 * Centralized TanStack Query key factory for planX caches.
 */

import type { CommentTargetType } from "@/types/planx";

export const queryKeys = {
  /** Public auth capability status. */
  authStatus: () => ["auth", "status"] as const,

  /** Currently authenticated user profile. */
  authMe: () => ["auth", "me"] as const,

  /** Owned AI Agent Bots list. */
  agentBots: () => ["agents"] as const,

  /** Owned MCP Bearer tokens list. */
  mcpTokens: () => ["mcp-tokens"] as const,

  /** Project members list query. */
  projectMembers: (projectId: string) => ["projects", projectId, "members"] as const,

  /** All projects list queries. */
  projects: () => ["projects"] as const,

  /** Filtered projects list query on the Home view. */
  projectsList: (filter: string, search: string, sortBy: string) =>
    ["projects", filter, search, sortBy] as const,

  /** Full Whiteboard canvas state for a project. */
  whiteboard: (projectId: string) => ["whiteboard", projectId] as const,

  /** All Node Kanban Plan queries (used for broad invalidation). */
  nodePlans: () => ["node-plan"] as const,

  /** Specific Node Kanban Plan query. */
  nodePlan: (nodeId: string) => ["node-plan", nodeId] as const,

  /** All Calendar queries scoped to a project. */
  calendarProject: (projectId: string) => ["calendar", projectId] as const,

  /** Calendar query for a specific project and date range. */
  calendarRange: (projectId: string, rangeStart: string, rangeEnd: string) =>
    ["calendar", projectId, rangeStart, rangeEnd] as const,

  /** All Comment queries scoped to a project. */
  commentsProject: (projectId: string) => ["comments", projectId] as const,

  /** Comment thread query for a specific target entity or date. */
  commentsThread: (
    projectId: string,
    targetType: CommentTargetType,
    targetKey: string
  ) => ["comments", projectId, targetType, targetKey] as const,
};
