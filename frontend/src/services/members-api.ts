/**
 * REST API client methods for Project membership and RBAC management.
 */

import { request } from "@/services/http-client";
import type {
  AddProjectMemberPayload,
  UpdateProjectMemberPayload,
} from "@/types/api-payloads";
import type { ProjectMember } from "@/types/planx";

export const membersApi = {
  /**
   * List all human and AI Agent members of a Project.
   *
   * @param projectId Target Project UUID.
   * @returns Ordered list of ProjectMember records.
   */
  listProjectMembers: (projectId: string) =>
    request<ProjectMember[]>(`/api/v1/projects/${projectId}/members`),

  /**
   * Add an existing human user or owned AI Agent Bot to a Project.
   *
   * @param projectId Target Project UUID.
   * @param payload Target user identifier or UUID plus desired RBAC role.
   * @returns Created ProjectMember record.
   */
  addProjectMember: (projectId: string, payload: AddProjectMemberPayload) =>
    request<ProjectMember>(`/api/v1/projects/${projectId}/members`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update an existing Project member's RBAC role.
   *
   * @param projectId Target Project UUID.
   * @param userId Target member User UUID.
   * @param payload Desired role update payload.
   * @returns Updated ProjectMember record.
   */
  updateProjectMember: (
    projectId: string,
    userId: string,
    payload: UpdateProjectMemberPayload
  ) =>
    request<ProjectMember>(`/api/v1/projects/${projectId}/members/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Remove a member from a Project (or leave the Project as self).
   *
   * @param projectId Target Project UUID.
   * @param userId Target member User UUID.
   * @returns Promise resolving when removal succeeds.
   */
  removeProjectMember: (projectId: string, userId: string) =>
    request<void>(`/api/v1/projects/${projectId}/members/${userId}`, {
      method: "DELETE",
    }),
};
