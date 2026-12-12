/**
 * TypeScript domain contracts mirrored 1-1 with FastAPI Pydantic schemas.
 */

export type ProjectStatus = "active" | "completed";
export type NodeShape = "rectangle" | "pill" | "diamond" | "circle";
export type NodeStatus = "not_started" | "in_progress" | "completed";
export type EdgeLineStyle = "solid" | "dashed";
export type ColumnRole = "backlog" | "custom" | "done";
export type WorkItemPriority = "low" | "medium" | "high" | "urgent";
export type RecurrenceStatus = "active" | "paused";
export type CommentTargetType = "whiteboard_node" | "work_item" | "calendar_day";
export type CommentAuthorType = "user" | "ai_agent";
export type ActorType = "human" | "agent";
export type ProjectRole = "owner" | "editor" | "viewer" | "agent";
export type McpScope = "mcp:read" | "mcp:write";

export interface UserSummary {
  id: string;
  username: string;
  display_name: string;
  email: string | null;
  avatar_url: string | null;
  actor_type: ActorType;
  is_active: boolean;
}

export interface AuthStatus {
  is_initialized: boolean;
  allow_signup: boolean;
  google_oauth_enabled: boolean;
}

export interface AuthUser {
  id: string;
  username: string;
  display_name: string;
  email: string | null;
  avatar_url: string | null;
  actor_type: ActorType;
  is_active: boolean;
  is_admin: boolean;
  has_password: boolean;
  linked_providers: string[];
  created_at: string;
  updated_at: string;
}

export interface AuthSessionResponse {
  user: AuthUser;
  access_token: string;
  token_type: string;
}

export interface AgentBot {
  id: string;
  username: string;
  display_name: string;
  avatar_url: string | null;
  actor_type: ActorType;
  is_active: boolean;
  owner_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectMember {
  id: string;
  project_id: string;
  user_id: string;
  role: ProjectRole;
  joined_at: string;
  user: UserSummary;
}

export interface McpToken {
  id: string;
  user_id: string;
  actor_user_id: string;
  actor: UserSummary;
  name: string;
  token_prefix: string;
  scopes: McpScope[];
  project_ids: string[] | null;
  last_used_at: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  created_at: string;
  is_active: boolean;
}

export interface McpTokenCreated extends McpToken {
  raw_token: string;
  mcp_endpoint: string;
  client_config: Record<string, unknown>;
}

export interface MiniNodePreview {
  id: string;
  position_x: number;
  position_y: number;
  shape: string;
  status: string;
}

export interface MiniEdgePreview {
  source_node_id: string;
  target_node_id: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string | null;
  end_date: string | null;
  completed_at: string | null;
  is_starred: boolean;
  is_archived: boolean;
  viewport_x: number;
  viewport_y: number;
  viewport_zoom: number;
  last_opened_at: string;
  created_at: string;
  updated_at: string;
  total_nodes: number;
  completed_nodes: number;
  total_tasks: number;
  completed_tasks: number;
  preview_nodes: MiniNodePreview[];
  preview_edges: MiniEdgePreview[];
  current_user_role: ProjectRole | null;
  member_count: number;
}

export interface WhiteboardNode {
  id: string;
  project_id: string;
  title: string;
  description: string;
  start_date: string | null;
  end_date: string | null;
  shape: NodeShape;
  color: string;
  status: NodeStatus;
  is_plan_completed: boolean;
  position_x: number;
  position_y: number;
  width: number | null;
  height: number | null;
  sort_order: number;
  total_tasks: number;
  done_tasks: number;
  comment_count: number;
  created_at: string;
  updated_at: string;
}

export interface WhiteboardEdge {
  id: string;
  project_id: string;
  source_node_id: string;
  target_node_id: string;
  source_handle: string | null;
  target_handle: string | null;
  label: string;
  line_style: EdgeLineStyle;
  created_at: string;
  updated_at: string;
}

export interface WhiteboardNote {
  id: string;
  project_id: string;
  content: string;
  color: string;
  position_x: number;
  position_y: number;
  width: number;
  height: number;
  created_at: string;
  updated_at: string;
}

export interface WhiteboardData {
  project: Project;
  nodes: WhiteboardNode[];
  edges: WhiteboardEdge[];
  notes: WhiteboardNote[];
}

export interface Subtask {
  id: string;
  work_item_id: string;
  title: string;
  is_completed: boolean;
  position: number;
}

export interface WorkItemDailyLog {
  id: string;
  work_item_id: string;
  log_date: string;
  is_completed: boolean;
  completed_at: string | null;
}

export interface WorkItem {
  id: string;
  project_id: string;
  node_id: string;
  column_id: string;
  title: string;
  description: string;
  priority: WorkItemPriority;
  labels: string[];
  start_date: string | null;
  due_date: string | null;
  is_recurring_daily: boolean;
  recurrence_status: RecurrenceStatus;
  recurrence_paused_at: string | null;
  position: number;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  subtasks: Subtask[];
  daily_logs: WorkItemDailyLog[];
  comment_count: number;
  node_title?: string | null;
  column_name?: string | null;
  column_role?: string | null;
  assignee_id: string | null;
  created_by_id: string | null;
  assignee: UserSummary | null;
  created_by: UserSummary | null;
}

export interface KanbanColumn {
  id: string;
  node_id: string;
  name: string;
  system_role: ColumnRole;
  position: number;
  work_items: WorkItem[];
}

export interface NodePlanData {
  project: Project;
  node: WhiteboardNode;
  all_nodes: WhiteboardNode[];
  columns: KanbanColumn[];
}

export interface CalendarOccurrence {
  work_item: WorkItem;
  occurrence_date: string | null;
  is_daily_instance: boolean;
  is_completed_for_date: boolean;
}

export interface CalendarDayCommentSummary {
  target_date: string;
  count: number;
}

export interface CalendarData {
  project: Project;
  nodes: WhiteboardNode[];
  scheduled_items: WorkItem[];
  daily_occurrences: CalendarOccurrence[];
  unscheduled_items: WorkItem[];
  recurring_items: WorkItem[];
  day_comment_counts: CalendarDayCommentSummary[];
}

export interface Comment {
  id: string;
  project_id: string;
  target_type: CommentTargetType;
  target_id: string | null;
  target_date: string | null;
  author_type: CommentAuthorType;
  author_id: string | null;
  author: UserSummary | null;
  content: string;
  created_at: string;
  updated_at: string;
}

export interface MediaAsset {
  id: string;
  project_id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  url: string;
  markdown: string;
  created_at: string;
}
