/**
 * REST API client methods for Authentication, Google OAuth URLs, Profiles, User search, and Agent Bots.
 */

import { getApiBaseUrl, request } from "@/services/http-client";
import type {
  ChangePasswordPayload,
  CreateAgentBotPayload,
  LoginPayload,
  RegisterPayload,
  SetPasswordPayload,
  UpdateAgentBotPayload,
  UpdateProfilePayload,
} from "@/types/api-payloads";
import type {
  AgentBot,
  AuthSessionResponse,
  AuthStatus,
  AuthUser,
  UserSummary,
} from "@/types/planx";

export const authApi = {
  /**
   * Fetch public auth capability flags (initialization, signup, and Google OAuth availability).
   *
   * @returns AuthStatus capability flags.
   */
  getAuthStatus: () => request<AuthStatus>("/api/v1/auth/status"),

  /**
   * Register a new human user account and establish an HttpOnly cookie session.
   *
   * @param payload Registration fields (username, display_name, optional email, password).
   * @returns Created user profile and access token.
   */
  register: (payload: RegisterPayload) =>
    request<AuthSessionResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Sign in using username or email plus password and set HttpOnly session cookies.
   *
   * @param payload Login identifier and password.
   * @returns Authenticated user profile and access token.
   */
  login: (payload: LoginPayload) =>
    request<AuthSessionResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Revoke the active refresh session and clear authentication cookies.
   *
   * @returns Promise resolving when logout completes.
   */
  logout: () =>
    request<void>("/api/v1/auth/logout", {
      method: "POST",
    }),

  /**
   * Fetch the currently authenticated user profile and linked OAuth providers.
   *
   * @returns Authenticated AuthUser profile.
   */
  getMe: () => request<AuthUser>("/api/v1/auth/me"),

  /**
   * Update the current user's display name, email, or avatar URL.
   *
   * @param payload Partial profile update fields.
   * @returns Updated AuthUser profile.
   */
  updateProfile: (payload: UpdateProfilePayload) =>
    request<AuthUser>("/api/v1/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Rotate the current user's existing local password and revoke other refresh sessions.
   *
   * @param payload Current password and desired new password.
   * @returns Promise resolving when password rotation succeeds.
   */
  changePassword: (payload: ChangePasswordPayload) =>
    request<void>("/api/v1/auth/change-password", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Establish a fallback local password for OAuth-only accounts.
   *
   * @param payload New local password.
   * @returns Updated AuthUser profile with has_password set to true.
   */
  setPassword: (payload: SetPasswordPayload) =>
    request<AuthUser>("/api/v1/auth/set-password", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Unlink a connected Google/Gmail identity from the authenticated user account.
   *
   * @returns Updated AuthUser profile.
   */
  unlinkGoogle: () =>
    request<AuthUser>("/api/v1/auth/oauth/google", {
      method: "DELETE",
    }),

  /**
   * Build the backend Google OAuth 2.0 redirect URL for browser navigation.
   *
   * @param options Optional post-callback relative path (`next`) and flow mode (`login` or `link`).
   * @returns Absolute backend URL starting the Google OAuth PKCE handshake.
   */
  getGoogleAuthUrl: (options?: { next?: string; mode?: "login" | "link" }): string => {
    const qs = new URLSearchParams();
    qs.set("next", options?.next || "/");
    qs.set("mode", options?.mode || "login");
    return `${getApiBaseUrl()}/api/v1/auth/google/login?${qs.toString()}`;
  },

  /**
   * Search active human users and the current user's owned AI Agent Bots.
   *
   * @param q Case-insensitive search query string.
   * @returns Matching UserSummary entries.
   */
  searchUsers: (q: string) => {
    const qs = new URLSearchParams({ q });
    return request<UserSummary[]>(`/api/v1/users/search?${qs.toString()}`);
  },

  /**
   * List all dedicated AI Agent Bot accounts owned by the authenticated human user.
   *
   * @returns List of AgentBot records.
   */
  listAgentBots: () => request<AgentBot[]>("/api/v1/agents"),

  /**
   * Create a new dedicated AI Agent Bot account owned by the current user.
   *
   * @param payload Bot username, display_name, and optional avatar_url.
   * @returns Created AgentBot record.
   */
  createAgentBot: (payload: CreateAgentBotPayload) =>
    request<AgentBot>("/api/v1/agents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update display name, avatar, or active flag of an owned AI Agent Bot.
   *
   * @param botId Target AgentBot UUID.
   * @param payload Partial update fields.
   * @returns Updated AgentBot record.
   */
  updateAgentBot: (botId: string, payload: UpdateAgentBotPayload) =>
    request<AgentBot>(`/api/v1/agents/${botId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Permanently delete an owned AI Agent Bot along with its memberships and MCP tokens.
   *
   * @param botId Target AgentBot UUID.
   * @returns Promise resolving when deletion succeeds.
   */
  deleteAgentBot: (botId: string) =>
    request<void>(`/api/v1/agents/${botId}`, {
      method: "DELETE",
    }),
};
