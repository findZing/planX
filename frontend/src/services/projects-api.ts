/**
 * Project REST API client methods.
 */

import { request } from "@/services/http-client";
import type {
  CreateProjectPayload,
  ListProjectsParams,
  UpdateProjectPayload,
} from "@/types/api-payloads";
import type { Project } from "@/types/planx";

export const projectsApi = {
  /**
   * List projects with optional filter, search, and sort query params.
   *
   * @param params Filter and sort options.
   * @returns Array of Project summaries.
   */
  listProjects: (params?: ListProjectsParams): Promise<Project[]> => {
    const qs = new URLSearchParams();
    if (params?.starred_only) qs.set("starred_only", "true");
    if (params?.archived_only) qs.set("archived_only", "true");
    if (params?.search) qs.set("search", params.search);
    if (params?.sort_by) qs.set("sort_by", params.sort_by);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<Project[]>(`/api/v1/projects${suffix}`);
  },

  /**
   * Create a new Project.
   *
   * @param payload Project creation body.
   * @returns Created Project.
   */
  createProject: (payload: CreateProjectPayload): Promise<Project> =>
    request<Project>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update an existing Project's metadata, timeline, or status.
   *
   * @param projectId Target Project UUID.
   * @param payload Partial project update body.
   * @returns Updated Project.
   */
  updateProject: (projectId: string, payload: UpdateProjectPayload): Promise<Project> =>
    request<Project>(`/api/v1/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Permanently delete a Project.
   *
   * @param projectId Target Project UUID.
   */
  deleteProject: (projectId: string): Promise<void> =>
    request<void>(`/api/v1/projects/${projectId}`, { method: "DELETE" }),
};
