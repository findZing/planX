/**
 * Kanban Plan, Column, WorkItem, Subtask, and Daily Log REST API client methods.
 */

import { request } from "@/services/http-client";
import type {
  CreateWorkItemPayload,
  MoveWorkItemPayload,
  SetNodeCompletionPayload,
  ToggleDailyLogPayload,
  UpdateSubtaskPayload,
  UpdateWorkItemPayload,
} from "@/types/api-payloads";
import type {
  KanbanColumn,
  NodePlanData,
  Subtask,
  WhiteboardNode,
  WorkItem,
} from "@/types/planx";

export const planApi = {
  /**
   * Fetch a WhiteboardNode's 1-1 Kanban Plan.
   *
   * @param nodeId Target WhiteboardNode UUID.
   * @returns NodePlanData including columns, items, and sibling nodes.
   */
  getNodePlan: (nodeId: string): Promise<NodePlanData> =>
    request<NodePlanData>(`/api/v1/nodes/${nodeId}/plan`),

  /**
   * Confirm or reopen completion of a Node Plan.
   *
   * @param nodeId Target WhiteboardNode UUID.
   * @param payload Completion flag and optional force override.
   * @returns Updated node and remaining incomplete task count.
   */
  setNodeCompletion: (
    nodeId: string,
    payload: SetNodeCompletionPayload
  ): Promise<{ node: WhiteboardNode; incomplete_task_count: number }> =>
    request(`/api/v1/nodes/${nodeId}/completion`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Create a custom column between Backlog and Done.
   *
   * @param nodeId Owning WhiteboardNode UUID.
   * @param name New column display name.
   * @returns Created KanbanColumn.
   */
  createColumn: (nodeId: string, name: string): Promise<KanbanColumn> =>
    request<KanbanColumn>(`/api/v1/nodes/${nodeId}/columns`, {
      method: "POST",
      body: JSON.stringify({ name }),
    }),

  /**
   * Rename an existing Kanban column.
   *
   * @param columnId Target KanbanColumn UUID.
   * @param name Updated column display name.
   * @returns Updated KanbanColumn.
   */
  updateColumn: (columnId: string, name: string): Promise<KanbanColumn> =>
    request<KanbanColumn>(`/api/v1/columns/${columnId}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),

  /**
   * Reorder custom middle columns within a Node Plan.
   *
   * @param nodeId Owning WhiteboardNode UUID.
   * @param column_ids Ordered custom column UUIDs.
   * @returns Reordered list of KanbanColumns.
   */
  reorderColumns: (nodeId: string, column_ids: string[]): Promise<KanbanColumn[]> =>
    request<KanbanColumn[]>(`/api/v1/nodes/${nodeId}/columns/reorder`, {
      method: "POST",
      body: JSON.stringify({ column_ids }),
    }),

  /**
   * Delete a custom column, optionally migrating existing items to targetColumnId.
   *
   * @param columnId Target KanbanColumn UUID.
   * @param targetColumnId Optional destination column UUID for task migration.
   */
  deleteColumn: (columnId: string, targetColumnId?: string): Promise<void> => {
    const qs = targetColumnId
      ? `?target_column_id=${encodeURIComponent(targetColumnId)}`
      : "";
    return request<void>(`/api/v1/columns/${columnId}${qs}`, { method: "DELETE" });
  },

  /**
   * Create a WorkItem inside a Node's Kanban Plan.
   *
   * @param nodeId Owning WhiteboardNode UUID.
   * @param payload WorkItem creation payload.
   * @returns Created WorkItem.
   */
  createWorkItem: (nodeId: string, payload: CreateWorkItemPayload): Promise<WorkItem> =>
    request<WorkItem>(`/api/v1/nodes/${nodeId}/work-items`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Update a WorkItem's fields, schedule, or recurrence settings.
   *
   * @param workItemId Target WorkItem UUID.
   * @param payload Partial work item update payload.
   * @returns Updated WorkItem.
   */
  updateWorkItem: (
    workItemId: string,
    payload: UpdateWorkItemPayload
  ): Promise<WorkItem> =>
    request<WorkItem>(`/api/v1/work-items/${workItemId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Move a WorkItem across columns or reorder within its column.
   *
   * @param workItemId Target WorkItem UUID.
   * @param payload Destination column and position index.
   * @returns Updated WorkItem.
   */
  moveWorkItem: (workItemId: string, payload: MoveWorkItemPayload): Promise<WorkItem> =>
    request<WorkItem>(`/api/v1/work-items/${workItemId}/move`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Toggle per-day completion state for a Daily Recurring WorkItem.
   *
   * @param workItemId Target recurring WorkItem UUID.
   * @param payload Target date and completion flag.
   * @returns Updated WorkItem with refreshed daily_logs.
   */
  toggleDailyLog: (
    workItemId: string,
    payload: ToggleDailyLogPayload
  ): Promise<WorkItem> =>
    request<WorkItem>(`/api/v1/work-items/${workItemId}/daily-logs`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  /**
   * Delete a WorkItem.
   *
   * @param workItemId Target WorkItem UUID.
   */
  deleteWorkItem: (workItemId: string): Promise<void> =>
    request<void>(`/api/v1/work-items/${workItemId}`, { method: "DELETE" }),

  /**
   * Add a checklist subtask to a WorkItem.
   *
   * @param workItemId Parent WorkItem UUID.
   * @param title Subtask title.
   * @returns Created Subtask.
   */
  createSubtask: (workItemId: string, title: string): Promise<Subtask> =>
    request<Subtask>(`/api/v1/work-items/${workItemId}/subtasks`, {
      method: "POST",
      body: JSON.stringify({ title }),
    }),

  /**
   * Update a subtask's title or completion flag.
   *
   * @param subtaskId Target Subtask UUID.
   * @param payload Partial subtask update payload.
   * @returns Updated Subtask.
   */
  updateSubtask: (subtaskId: string, payload: UpdateSubtaskPayload): Promise<Subtask> =>
    request<Subtask>(`/api/v1/subtasks/${subtaskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  /**
   * Delete a subtask.
   *
   * @param subtaskId Target Subtask UUID.
   */
  deleteSubtask: (subtaskId: string): Promise<void> =>
    request<void>(`/api/v1/subtasks/${subtaskId}`, { method: "DELETE" }),
};
