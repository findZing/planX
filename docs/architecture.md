# Kiến trúc hệ thống, Luồng xử lý & Vòng đời dữ liệu — planX

Tài liệu này mô tả kiến trúc tổng thể, các luồng xử lý nghiệp vụ chính (Authentication, Google/Gmail OAuth 2.0, Project RBAC, MCP theo User & AI Agent Bots, SSE realtime) và vòng đời dữ liệu của **planX**. Tài liệu được cập nhật mỗi khi bổ sung hoặc thay đổi nghiệp vụ theo quy ước trong [AGENTS.md](../AGENTS.md).

---

## 1. Kiến trúc tổng thể hệ thống

```mermaid
flowchart TB
    subgraph Clients["Clients"]
        WEB["Next.js Frontend\n(React 19 + TanStack Query + Zustand)"]
        AGENTS["AI Agents (Antigravity / Cursor / Claude Code)\nAuthorization: Bearer plx_live_..."]
    end

    subgraph Backend["FastAPI + FastMCP Backend (Docker)"]
        REST["REST API v1 (/api/v1/*)\nCookie JWT + CSRF Origin Guard"]
        SSE["SSE Stream (/api/v1/events/stream)\nEventBroadcaster (User-scoped)"]
        MCP_MW["McpAuthMiddleware\n(Pure ASGI Middleware)"]
        FASTMCP["FastMCP Streamable HTTP (/mcp)\n29 Tools (stateless_http=True)"]
        AUTHZ["AuthorizationService\n(Project RBAC ∩ MCP Token Scopes)"]
        SVC["Domain Services\n(Auth, GoogleOAuth, Member, McpToken, Project, Whiteboard, Plan, Calendar, Comment, Media)"]
        REPO["Repositories (Async SQLAlchemy)"]
    end

    subgraph Storage["Storage & External"]
        PG[("PostgreSQL 16\nusers, user_oauth_accounts, user_sessions,\nmcp_tokens, project_members, projects, ...")]
        DISK[("Upload Volume\n(UPLOAD_DIR)")]
        GOOGLE["Google OAuth 2.0 / OIDC\n(Auth, Token, JWKS)"]
    end

    WEB -- "HTTPS/HTTP + HttpOnly Cookies" --> REST
    WEB -- "EventSource (withCredentials)" --> SSE
    AGENTS -- "Streamable HTTP + Bearer PAT/Bot Key" --> MCP_MW
    MCP_MW --> FASTMCP --> SVC
    REST --> SVC
    SVC --> AUTHZ --> REPO
    SVC --> SSE
    SVC --> GOOGLE
    REPO --> PG
    SVC --> DISK
```

---

## 2. Luồng Authentication (Password, Refresh Rotation & Legacy Bootstrap)

```mermaid
sequenceDiagram
    actor U as User (Browser)
    participant FE as Next.js (http-client + AuthProvider)
    participant BE as FastAPI (/api/v1/auth/*)
    participant DB as PostgreSQL

    Note over BE,DB: Startup lifespan: nếu LEGACY_OWNER_USERNAME/PASSWORD được cấu hình,<br/>tự động tạo user và gán owner cho toàn bộ project chưa có project_members.

    U->>FE: Nhập username/email + password
    FE->>BE: POST /api/v1/auth/login (credentials: include)
    BE->>DB: Tra cứu User & verify scrypt hash (asyncio.to_thread)
    BE->>DB: Lưu UserSession (SHA-256 refresh token hash)
    BE-->>FE: Set HttpOnly cookies (planx_access_token + planx_refresh_token)
    FE->>BE: GET /api/v1/events/stream (withCredentials: true)

    Note over FE,BE: Khi access token hết hạn (401)
    FE->>BE: POST /api/v1/auth/refresh (deduplicated)
    BE->>DB: Revoke session cũ & cấp cặp cookie mới (token rotation)
    BE-->>FE: 200 OK + cookies mới
    FE->>BE: Retry request ban đầu tự động
```

---

## 3. Luồng đăng nhập Gmail / Google OAuth 2.0 (OIDC + PKCE)

```mermaid
sequenceDiagram
    actor U as User (Browser)
    participant FE as Next.js (/login hoặc /settings)
    participant BE as FastAPI (/api/v1/auth/google/*)
    participant G as Google OAuth 2.0 / OIDC
    participant DB as PostgreSQL

    U->>FE: Bấm "Continue with Google" (hoặc "Link Google")
    FE->>BE: GET /api/v1/auth/google/login?next=/&mode=login|link
    BE-->>U: Set HttpOnly signed cookie (state, nonce, code_verifier, mode, next) + 302
    U->>G: Xác thực tài khoản Gmail (PKCE S256, scope: openid email profile)
    G-->>BE: GET /api/v1/auth/google/callback?code=...&state=...
    BE->>BE: Xác thực state cookie chống CSRF
    BE->>G: POST GOOGLE_TOKEN_URL (code + code_verifier + client_secret)
    G-->>BE: id_token (RS256)
    BE->>G: Verify chữ ký JWKS qua asyncio.to_thread (iss, aud, exp, nonce, email_verified=true)
    BE->>DB: 1) Tìm (google, sub) -> 2) Hoặc auto-link email đã verify -> 3) Hoặc tạo User mới (password_hash=NULL)
    BE->>DB: Tạo UserSession
    BE-->>U: Set HttpOnly auth cookies + 302 Redirect -> FRONTEND_URL + next
```

---

## 4. Luồng truy cập MCP theo User & AI Agent Bots (Phương án 1)

Hệ thống hỗ trợ song song **Personal Access Token (PAT)** (hành động thay mặt human user) và **Dedicated AI Agent Bot Token** (`users.actor_type = 'agent'` với `owner_user_id` trỏ tới chủ sở hữu):

```mermaid
flowchart TD
    REQ["MCP Request tới /mcp\nAuthorization: Bearer plx_live_..."] --> MW["McpAuthMiddleware (Pure ASGI)"]
    MW --> HAS_TOK{"Có Bearer / X-API-Key?"}
    HAS_TOK -- Không --> R401["401 Unauthorized\nWWW-Authenticate: Bearer"]
    HAS_TOK -- Có --> HASH["SHA-256 hash & tra bảng mcp_tokens"]
    HASH --> VALID{"Token active, chưa revoke,\nchưa hết hạn, actor & owner active?"}
    VALID -- Không --> R401
    VALID -- Có --> THROTTLE["Cập nhật last_used_at\n(throttled theo MCP_LAST_USED_THROTTLE_SECONDS)"]
    THROTTLE --> CTX["Gắn AuthContext vào ContextVar\n(user_id, actor_type, scopes, allowed_project_ids)"]
    CTX --> TOOL["FastMCP Tool Execution\n(planx_service_context -> PlanXService)"]
    TOOL --> AUTHZ["AuthorizationService\nKiểm tra: Token Scope ∩ allowed_project_ids ∩ ProjectMember role"]
    AUTHZ -- Từ chối --> ERR["MCP Tool Error (isError=true, FORBIDDEN)"]
    AUTHZ -- Hợp lệ --> EXEC["Thực thi nghiệp vụ DB\nGhi author_id / created_by_id\nComment.author_type = 'ai_agent'"]
    EXEC --> SSE["Đẩy SSE tới các thành viên Project"]
    SSE --> RESET["finally: reset ContextVar"]
```

---

## 5. Mô hình dữ liệu & Vòng đời thực thể

```mermaid
erDiagram
    users ||--o{ user_oauth_accounts : links
    users ||--o{ user_sessions : holds
    users ||--o{ users : owns_agent_bots
    users ||--o{ mcp_tokens : creates
    users ||--o{ mcp_tokens : acts_as
    users ||--o{ project_members : joins
    projects ||--o{ project_members : has_members

    projects ||--o{ whiteboard_nodes : contains
    projects ||--o{ whiteboard_edges : connects
    projects ||--o{ whiteboard_notes : annotates
    projects ||--o{ media_assets : stores
    projects ||--o{ comments : hosts

    whiteboard_nodes ||--o{ kanban_columns : owns_1_to_1_plan
    kanban_columns ||--o{ work_items : contains
    work_items ||--o{ subtasks : breaks_down
    work_items ||--o{ work_item_daily_logs : tracks_daily
    users ||--o{ work_items : assigned_to
    users ||--o{ comments : authored_by
```

### Quy tắc vòng đời & bất biến dữ liệu (Domain Invariants)
1. **Phân quyền Project RBAC (`owner` | `editor` | `agent` | `viewer`)**:
   - Tạo Project tự động gắn người tạo làm `owner` (nếu tạo qua Agent Bot token thì chủ nhân bot làm `owner` và bot làm `agent`).
   - Luôn bảo vệ ít nhất 1 `owner` trên mỗi Project.
   - Mọi truy cập vào sub-entity (`node_id`, `edge_id`, `note_id`, `column_id`, `work_item_id`, `subtask_id`, `comment_id`, `asset_id`) đều kiểm tra quyền trên `project_id` sở hữu để chống IDOR.
   - Hard-delete Project chỉ cho phép `owner` qua Web/REST, luôn bị chặn qua MCP.
2. **Khung thời gian phân cấp nghiêm ngặt**: `Project [start_date, end_date]` ⊇ `WhiteboardNode [start_date, end_date]` ⊇ `WorkItem [start_date, due_date]`. Thu hẹp mốc thời gian cha khi con nằm ngoài khoảng đều bị từ chối (`TimelineViolationError`).
3. **Đồng bộ trạng thái Node ↔ Task (Kanban Plan)**:
   - Trên giao diện Project Workspace, tab Kanban của từng Node hiển thị dưới tên **Task** (`?view=task`, tương thích ngược `?view=plan`), trong khi REST endpoint `/api/v1/nodes/{node_id}/plan` và MCP tools (`get_node_plan`, `manage_plan_columns`, `set_node_plan_completion`) giữ nguyên để đảm bảo tương thích ngược.
   - Cột `Backlog` (đầu) và `Done` (cuối) bị khóa, không thể xóa.
   - `WhiteboardNode.status`: `completed` khi `is_plan_completed = true`; `in_progress` khi có ≥ 1 `WorkItem` rời khỏi `Backlog`; ngược lại `not_started`.
4. **Daily Recurring WorkItem**: sinh bản ghi hiển thị theo ngày trên Calendar cho đến khi Project chuyển `completed` hoặc task chuyển `recurrence_status = 'paused'` (giữ nguyên toàn bộ lịch sử `work_item_daily_logs`).
5. **Cô lập SSE realtime**: `EventBroadcaster` lưu tập `project_ids` được phép cho từng kết nối theo `user_id`, chỉ phát sự kiện tới các thành viên thuộc project phát sinh thay đổi.
