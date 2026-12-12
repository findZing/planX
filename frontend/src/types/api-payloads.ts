/**
 * Explicit request payload interfaces for planX REST API endpoints.
 */

import type {
  CommentTargetType,
  McpScope,
  NodeShape,
  ProjectRole,
  ProjectStatus,
  RecurrenceStatus,
  WorkItemPriority,
} from "@/types/planx";

export interface RegisterPayload {
  username: string;
  display_name: string;
  email?: string | null;
  password: string;
}

export interface LoginPayload {
  identifier: string;
  password: string;
}

export interface UpdateProfilePayload {
  display_name?: string;
  email?: string | null;
  avatar_url?: string | null;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface SetPasswordPayload {
  new_password: string;
}

export interface CreateAgentBotPayload {
  username: string;
  display_name: string;
  avatar_url?: string | null;
}

export interface UpdateAgentBotPayload {
  display_name?: string;
  avatar_url?: string | null;
  is_active?: boolean;
}

export interface AddProjectMemberPayload {
  user_id?: string;
  identifier?: string;
  role: ProjectRole;
}

export interface UpdateProjectMemberPayload {
  role: ProjectRole;
}

export interface CreateMcpTokenPayload {
  name: string;
  actor_user_id?: string | null;
  scopes: McpScope[];
  project_ids?: string[] | null;
  expires_in_days?: number | null;
}

export interface ListProjectsParams {
  starred_only?: boolean;
  archived_only?: boolean;
  search?: string;
  sort_by?: "last_opened" | "updated" | "name";
}

export interface CreateProjectPayload {
  name: string;
  description?: string;
  start_date?: string | null;
  end_date?: string | null;
}

export interface UpdateProjectPayload {
  name?: string;
  description?: string;
  status?: ProjectStatus;
  start_date?: string | null;
  end_date?: string | null;
  clear_start_date?: boolean;
  clear_end_date?: boolean;
  is_starred?: boolean;
  is_archived?: boolean;
}

export interface CreateNodePayload {
  title: string;
  description?: string;
  start_date?: string | null;
  end_date?: string | null;
  shape?: NodeShape;
  color?: string;
  position_x?: number;
  position_y?: number;
}

export interface UpdateNodePayload {
  title?: string;
  description?: string;
  start_date?: string | null;
  end_date?: string | null;
  clear_start_date?: boolean;
  clear_end_date?: boolean;
  shape?: NodeShape;
  color?: string;
  position_x?: number;
  position_y?: number;
}

export interface NodePositionPayload {
  id: string;
  position_x: number;
  position_y: number;
}

export interface CreateEdgePayload {
  source_node_id: string;
  target_node_id: string;
  label?: string;
  line_style?: "solid" | "dashed";
}

export interface UpdateEdgePayload {
  label?: string;
  line_style?: "solid" | "dashed";
}

export interface CreateNotePayload {
  content?: string;
  color?: string;
  position_x?: number;
  position_y?: number;
}

export interface UpdateNotePayload {
  content?: string;
  color?: string;
  position_x?: number;
  position_y?: number;
}

export interface SetNodeCompletionPayload {
  is_completed: boolean;
  force?: boolean;
}

export interface CreateWorkItemPayload {
  title: string;
  column_id?: string;
  description?: string;
  priority?: WorkItemPriority;
  labels?: string[];
  start_date?: string | null;
  due_date?: string | null;
  is_recurring_daily?: boolean;
  assignee_id?: string | null;
}

export interface UpdateWorkItemPayload {
  title?: string;
  column_id?: string;
  description?: string;
  priority?: WorkItemPriority;
  labels?: string[];
  start_date?: string | null;
  due_date?: string | null;
  clear_start_date?: boolean;
  clear_due_date?: boolean;
  is_recurring_daily?: boolean;
  recurrence_status?: RecurrenceStatus;
  assignee_id?: string | null;
  clear_assignee?: boolean;
}

export interface MoveWorkItemPayload {
  target_column_id: string;
  position: number;
}

export interface ToggleDailyLogPayload {
  log_date: string;
  is_completed: boolean;
}

export interface UpdateSubtaskPayload {
  title?: string;
  is_completed?: boolean;
}

export interface ListCommentsParams {
  target_type: CommentTargetType;
  target_id?: string;
  target_date?: string;
}

export interface CreateCommentPayload {
  target_type: CommentTargetType;
  target_id?: string | null;
  target_date?: string | null;
  content: string;
}
