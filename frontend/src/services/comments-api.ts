/**
 * Polymorphic Comment REST API client methods.
 */

import { request } from "@/services/http-client";
import type { CreateCommentPayload, ListCommentsParams } from "@/types/api-payloads";
import type { Comment } from "@/types/planx";

export const commentsApi = {
  /**
   * List comments attached to a WhiteboardNode, WorkItem, or CalendarDay.
   *
   * @param projectId Owning Project UUID.
   * @param params Target discriminator and identifier/date.
   * @returns Ordered array of Comments.
   */
  listComments: (projectId: string, params: ListCommentsParams): Promise<Comment[]> => {
    const qs = new URLSearchParams({ target_type: params.target_type });
    if (params.target_id) qs.set("target_id", params.target_id);
    if (params.target_date) qs.set("target_date", params.target_date);
    return request<Comment[]>(`/api/v1/projects/${projectId}/comments?${qs.toString()}`);
  },

  /**
   * Create a new Markdown + Image comment.
   *
   * @param projectId Owning Project UUID.
   * @param payload Comment creation payload.
   * @returns Created Comment.
   */
  createComment: (projectId: string, payload: CreateCommentPayload): Promise<Comment> =>
    request<Comment>(`/api/v1/projects/${projectId}/comments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Delete a comment by ID.
   *
   * @param commentId Target Comment UUID.
   */
  deleteComment: (commentId: string): Promise<void> =>
    request<void>(`/api/v1/comments/${commentId}`, { method: "DELETE" }),
};
