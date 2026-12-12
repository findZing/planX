/**
 * Backward-compatible unified API client barrel combining all domain API modules.
 */

import { authApi } from "@/services/auth-api";
import { calendarApi } from "@/services/calendar-api";
import { commentsApi } from "@/services/comments-api";
import { mcpTokensApi } from "@/services/mcp-tokens-api";
import { mediaApi } from "@/services/media-api";
import { membersApi } from "@/services/members-api";
import { planApi } from "@/services/plan-api";
import { projectsApi } from "@/services/projects-api";
import { whiteboardApi } from "@/services/whiteboard-api";

export { ApiError, getApiBaseUrl, resolveMediaUrl } from "@/services/http-client";

export const apiClient = {
  ...authApi,
  ...membersApi,
  ...mcpTokensApi,
  ...projectsApi,
  ...whiteboardApi,
  ...planApi,
  ...calendarApi,
  ...commentsApi,
  ...mediaApi,
};
