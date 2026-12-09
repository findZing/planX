/**
 * Whiteboard REST API client methods (canvas, nodes, edges, notes, layout).
 */

import { request } from "@/services/http-client";
import type {
  CreateEdgePayload,
  CreateNodePayload,
  CreateNotePayload,
  NodePositionPayload,
  UpdateEdgePayload,
  UpdateNodePayload,
  UpdateNotePayload,
} from "@/types/api-payloads";
import type {
  WhiteboardData,
  WhiteboardEdge,
  WhiteboardNode,
  WhiteboardNote,
} from "@/types/planx";

export const whiteboardApi = {
  /**
   * Fetch the complete Whiteboard payload for a Project.
   *
   * @param projectId Target Project UUID.
   * @returns WhiteboardData including project, nodes, edges, and notes.
   */
  getWhiteboard: (projectId: string): Promise<WhiteboardData> =>
    request<WhiteboardData>(`/api/v1/projects/${projectId}/whiteboard`),

  /**
   * Create a new WhiteboardNode stage.
   *
   * @param projectId Owning Project UUID.
   * @param payload Node creation payload.
   * @returns Created WhiteboardNode.
   */
  createNode: (projectId: string, payload: CreateNodePayload): Promise<WhiteboardNode> =>
    request<WhiteboardNode>(`/api/v1/projects/${projectId}/nodes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update an existing WhiteboardNode.
   *
   * @param nodeId Target WhiteboardNode UUID.
   * @param payload Partial node update payload.
   * @returns Updated WhiteboardNode.
   */
  updateNode: (nodeId: string, payload: UpdateNodePayload): Promise<WhiteboardNode> =>
    request<WhiteboardNode>(`/api/v1/nodes/${nodeId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Persist dragged node coordinates in a single batch request.
   *
   * @param projectId Owning Project UUID.
   * @param positions Updated node coordinate list.
   * @returns Updated WhiteboardNode list.
   */
  batchUpdatePositions: (
    projectId: string,
    positions: NodePositionPayload[]
  ): Promise<WhiteboardNode[]> =>
    request<WhiteboardNode[]>(`/api/v1/projects/${projectId}/whiteboard/positions`, {
      method: "PATCH",
      body: JSON.stringify({ positions }),
    }),

  /**
   * Delete a WhiteboardNode and its 1-1 Kanban Plan.
   *
   * @param nodeId Target WhiteboardNode UUID.
   */
  deleteNode: (nodeId: string): Promise<void> =>
    request<void>(`/api/v1/nodes/${nodeId}`, { method: "DELETE" }),

  /**
   * Run DAG topological auto-layout on a Project's Whiteboard.
   *
   * @param projectId Target Project UUID.
   * @param direction Layout orientation ('LR' or 'TB').
   * @returns Re-positioned WhiteboardNode list.
   */
  autoLayoutWhiteboard: (
    projectId: string,
    direction: "LR" | "TB" = "LR"
  ): Promise<WhiteboardNode[]> =>
    request<WhiteboardNode[]>(`/api/v1/projects/${projectId}/whiteboard/auto-layout`, {
      method: "POST",
      body: JSON.stringify({ direction }),
    }),

  /**
   * Connect two WhiteboardNodes with a directed edge.
   *
   * @param projectId Owning Project UUID.
   * @param payload Edge creation payload.
   * @returns Created WhiteboardEdge.
   */
  createEdge: (projectId: string, payload: CreateEdgePayload): Promise<WhiteboardEdge> =>
    request<WhiteboardEdge>(`/api/v1/projects/${projectId}/edges`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update an edge's label or line style.
   *
   * @param edgeId Target WhiteboardEdge UUID.
   * @param payload Partial edge update payload.
   * @returns Updated WhiteboardEdge.
   */
  updateEdge: (edgeId: string, payload: UpdateEdgePayload): Promise<WhiteboardEdge> =>
    request<WhiteboardEdge>(`/api/v1/edges/${edgeId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Delete a WhiteboardEdge.
   *
   * @param edgeId Target WhiteboardEdge UUID.
   */
  deleteEdge: (edgeId: string): Promise<void> =>
    request<void>(`/api/v1/edges/${edgeId}`, { method: "DELETE" }),

  /**
   * Create a sticky note on the Whiteboard.
   *
   * @param projectId Owning Project UUID.
   * @param payload Note creation payload.
   * @returns Created WhiteboardNote.
   */
  createNote: (projectId: string, payload: CreateNotePayload): Promise<WhiteboardNote> =>
    request<WhiteboardNote>(`/api/v1/projects/${projectId}/notes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update a sticky note's content, color, or coordinates.
   *
   * @param noteId Target WhiteboardNote UUID.
   * @param payload Partial note update payload.
   * @returns Updated WhiteboardNote.
   */
  updateNote: (noteId: string, payload: UpdateNotePayload): Promise<WhiteboardNote> =>
    request<WhiteboardNote>(`/api/v1/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Delete a sticky note.
   *
   * @param noteId Target WhiteboardNote UUID.
   */
  deleteNote: (noteId: string): Promise<void> =>
    request<void>(`/api/v1/notes/${noteId}`, { method: "DELETE" }),
};
