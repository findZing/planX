"""End-to-end tests for Auth, Legacy Seeding, Google/Gmail OAuth, RBAC/IDOR, Agent Bots, MCP Auth, and SSE Isolation."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, AsyncGenerator
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.session import Base, get_db_session
from app.main import app
from app.mcp.server import mcp_server
from app.models.entities import Project
from app.services import google_oauth_service
from app.services.auth_service import AuthService
from app.services.events import EventBroadcaster


@pytest_asyncio.fixture
async def api_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncGenerator[tuple[async_sessionmaker[AsyncSession], AsyncClient], None]:
    """Spin up an isolated in-memory SQLite DB bound to both FastAPI and McpAuthMiddleware."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "10")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000")
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "localhost:*,127.0.0.1:*,testserver,testserver:*")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv(
        "AUTH_SECRET_KEY",
        "test-only-auth-secret-key-with-sufficient-entropy-32-bytes",
    )
    monkeypatch.setenv("AUTH_ALLOW_SIGNUP", "true")
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:3000")
    monkeypatch.setenv("LEGACY_OWNER_USERNAME", "")
    monkeypatch.setenv("LEGACY_OWNER_PASSWORD", "")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "")
    monkeypatch.setenv("GOOGLE_ALLOWED_DOMAINS", "")
    get_settings.cache_clear()

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as sess:
            yield sess

    app.dependency_overrides[get_db_session] = _override_get_db
    monkeypatch.setattr("app.mcp.auth_middleware.AsyncSessionLocal", session_factory)
    monkeypatch.setattr("app.mcp.context.AsyncSessionLocal", session_factory)

    # Allow testserver Host on FastMCP transport security during HTTP tests
    if "testserver" not in mcp_server.settings.transport_security.allowed_hosts:
        mcp_server.settings.transport_security.allowed_hosts.append("testserver")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
        yield session_factory, client

    app.dependency_overrides.clear()
    await engine.dispose()
    get_settings.cache_clear()


async def _register_user(
    client: AsyncClient,
    username: str,
    password: str = "secret123",
    email: str | None = None,
) -> dict[str, Any]:
    """Register a user and return the response JSON (contains user + access_token)."""
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "display_name": username.capitalize(),
            "email": email,
            "password": password,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_legacy_owner_tester1_seed_claims_unowned_projects(
    api_env: tuple[async_sessionmaker[AsyncSession], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify configured legacy owner (tester1/tester1) is seeded and owns all legacy projects."""
    session_factory, client = api_env
    monkeypatch.setenv("LEGACY_OWNER_USERNAME", "tester1")
    monkeypatch.setenv("LEGACY_OWNER_PASSWORD", "tester1")
    get_settings.cache_clear()

    async with session_factory() as session:
        legacy_proj = Project(name="Legacy Roadmap v1", description="Pre-auth project")
        session.add(legacy_proj)
        await session.commit()
        legacy_id = str(legacy_proj.id)

    async with session_factory() as session:
        seeded = await AuthService(session).ensure_legacy_owner_seeded()
        assert seeded is not None and seeded.username == "tester1"

    # Login with tester1 / tester1
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "tester1", "password": "tester1"},
    )
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]

    projects_res = await client.get("/api/v1/projects", headers=_bearer(token))
    assert projects_res.status_code == 200
    projects = projects_res.json()
    assert len(projects) == 1
    assert projects[0]["id"] == legacy_id
    assert projects[0]["current_user_role"] == "owner"


@pytest.mark.asyncio
async def test_auth_refresh_logout_signup_policy_and_csrf(
    api_env: tuple[async_sessionmaker[AsyncSession], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify cookie login, refresh rotation, logout revocation, CSRF check, and AUTH_ALLOW_SIGNUP."""
    _session_factory, client = api_env

    # Unauthenticated request rejected
    unauth = await client.get("/api/v1/projects")
    assert unauth.status_code == 401

    # Register first user via cookies
    reg = await _register_user(client, "alice", "pass1234", "alice@example.com")
    assert reg["user"]["is_admin"] is True

    # Cookie-based GET works
    me_res = await client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "alice"

    # Cross-site Origin on cookie mutation blocked by CSRF check
    csrf_res = await client.post(
        "/api/v1/projects",
        json={"name": "Blocked CSRF"},
        headers={"Origin": "https://evil.example"},
    )
    assert csrf_res.status_code == 403
    assert csrf_res.json()["error"]["code"] == "CSRF_ORIGIN_MISMATCH"

    # Refresh rotates cookie cleanly
    refresh_res = await client.post("/api/v1/auth/refresh")
    assert refresh_res.status_code == 200

    # Logout revokes session
    logout_res = await client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 204
    assert (await client.get("/api/v1/auth/me")).status_code == 401

    # Disable public signup -> new registration fails
    monkeypatch.setenv("AUTH_ALLOW_SIGNUP", "false")
    get_settings.cache_clear()
    blocked_reg = await client.post(
        "/api/v1/auth/register",
        json={"username": "bob", "display_name": "Bob", "password": "secret123"},
    )
    assert blocked_reg.status_code == 403


@pytest.mark.asyncio
async def test_google_gmail_oauth_login_autolink_and_unlink_protection(
    api_env: tuple[async_sessionmaker[AsyncSession], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Google OAuth PKCE redirect, RS256 JWKS verification, user creation, auto-link, and unlink guard."""
    _session_factory, client = api_env
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/v1/auth/google/callback")
    get_settings.cache_clear()

    # Generate ephemeral RSA keypair for mocking Google JWKS
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    monkeypatch.setattr(
        google_oauth_service,
        "get_google_jwk_client",
        lambda: SimpleNamespace(
            get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
        ),
    )

    status_res = await client.get("/api/v1/auth/status")
    assert status_res.json()["google_oauth_enabled"] is True

    # Step 1: Start Google OAuth redirect
    login_redirect = await client.get("/api/v1/auth/google/login?next=/settings", follow_redirects=False)
    assert login_redirect.status_code == 302
    loc = urlparse(login_redirect.headers["location"])
    qs = parse_qs(loc.query)
    assert loc.netloc == "accounts.google.com"
    assert qs["code_challenge_method"] == ["S256"]
    state = qs["state"][0]
    nonce = qs["nonce"][0]

    # Mock Google token exchange returning a signed RS256 id_token
    now = datetime.now(timezone.utc)
    fake_id_token = jwt.encode(
        {
            "iss": "https://accounts.google.com",
            "aud": "test-google-client-id.apps.googleusercontent.com",
            "sub": "google-sub-123456",
            "email": "gmailuser@gmail.com",
            "email_verified": True,
            "name": "Gmail User",
            "picture": "https://lh3.googleusercontent.com/avatar.png",
            "nonce": nonce,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        private_key,
        algorithm="RS256",
    )

    async def _fake_exchange(_self: Any, code: str, code_verifier: str) -> str:
        assert code == "auth-code-ok"
        assert len(code_verifier) >= 32
        return fake_id_token

    monkeypatch.setattr(
        google_oauth_service.GoogleOAuthService,
        "exchange_code_for_id_token",
        _fake_exchange,
    )

    # Step 2: Callback completes and sets session cookies
    cb = await client.get(
        f"/api/v1/auth/google/callback?code=auth-code-ok&state={state}",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/settings"

    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["email"] == "gmailuser@gmail.com"
    assert me_body["has_password"] is False
    assert me_body["linked_providers"] == ["google"]

    # Unlinking Google without a local password must fail (409)
    unlink_blocked = await client.delete("/api/v1/auth/oauth/google")
    assert unlink_blocked.status_code == 409

    # Set fallback local password -> now unlink succeeds
    set_pw = await client.post("/api/v1/auth/set-password", json={"new_password": "backup123"})
    assert set_pw.status_code == 200
    assert set_pw.json()["has_password"] is True

    unlinked = await client.delete("/api/v1/auth/oauth/google")
    assert unlinked.status_code == 200
    assert unlinked.json()["linked_providers"] == []


@pytest.mark.asyncio
async def test_project_rbac_idor_protection_and_member_management(
    api_env: tuple[async_sessionmaker[AsyncSession], AsyncClient],
) -> None:
    """Verify strict multi-user project isolation, RBAC roles, IDOR blocking, and last-owner guard."""
    _session_factory, client = api_env

    alice = await _register_user(client, "alice_rbac")
    bob = await _register_user(client, "bob_rbac")
    alice_hdr = _bearer(alice["access_token"])
    bob_hdr = _bearer(bob["access_token"])

    # Alice creates a project, node, task, comment, and image
    proj = (
        await client.post("/api/v1/projects", json={"name": "Alice Secret"}, headers=alice_hdr)
    ).json()
    node = (
        await client.post(
            f"/api/v1/projects/{proj['id']}/nodes",
            json={"title": "Phase 1"},
            headers=alice_hdr,
        )
    ).json()
    task = (
        await client.post(
            f"/api/v1/nodes/{node['id']}/work-items",
            json={"title": "Secret Task"},
            headers=alice_hdr,
        )
    ).json()
    comment = (
        await client.post(
            f"/api/v1/projects/{proj['id']}/comments",
            json={"target_type": "work_item", "target_id": task["id"], "content": "Private note"},
            headers=alice_hdr,
        )
    ).json()

    # Bob sees zero projects and is blocked from every direct IDOR route
    assert (await client.get("/api/v1/projects", headers=bob_hdr)).json() == []
    assert (await client.get(f"/api/v1/projects/{proj['id']}", headers=bob_hdr)).status_code == 403
    assert (await client.get(f"/api/v1/nodes/{node['id']}/plan", headers=bob_hdr)).status_code == 403
    assert (
        await client.patch(
            f"/api/v1/work-items/{task['id']}", json={"title": "Hacked"}, headers=bob_hdr
        )
    ).status_code == 403
    assert (
        await client.delete(f"/api/v1/comments/{comment['id']}", headers=bob_hdr)
    ).status_code == 403

    # Alice invites Bob as viewer -> Bob can read but cannot write
    add_res = await client.post(
        f"/api/v1/projects/{proj['id']}/members",
        json={"identifier": "bob_rbac", "role": "viewer"},
        headers=alice_hdr,
    )
    assert add_res.status_code == 201
    assert (await client.get(f"/api/v1/projects/{proj['id']}", headers=bob_hdr)).status_code == 200
    assert (
        await client.post(
            f"/api/v1/nodes/{node['id']}/work-items",
            json={"title": "Viewer Write Attempt"},
            headers=bob_hdr,
        )
    ).status_code == 403

    # Upgrade Bob to editor -> Bob can create task & assign himself, cannot delete project
    await client.patch(
        f"/api/v1/projects/{proj['id']}/members/{bob['user']['id']}",
        json={"role": "editor"},
        headers=alice_hdr,
    )
    bob_task = await client.post(
        f"/api/v1/nodes/{node['id']}/work-items",
        json={"title": "Bob Task", "assignee_id": bob["user"]["id"]},
        headers=bob_hdr,
    )
    assert bob_task.status_code == 201
    assert bob_task.json()["assignee"]["username"] == "bob_rbac"
    assert (
        await client.delete(f"/api/v1/projects/{proj['id']}", headers=bob_hdr)
    ).status_code == 403

    # Alice cannot demote or remove herself as the last owner
    demote_last = await client.patch(
        f"/api/v1/projects/{proj['id']}/members/{alice['user']['id']}",
        json={"role": "editor"},
        headers=alice_hdr,
    )
    assert demote_last.status_code == 409


@pytest.mark.asyncio
async def test_mcp_bearer_token_scoping_and_agent_bot_identity(
    api_env: tuple[async_sessionmaker[AsyncSession], AsyncClient],
) -> None:
    """Verify Option 1 MCP Bearer Auth: 401 guard, PAT scoping, project allow-list, and Agent Bot tokens."""
    _session_factory, client = api_env

    async with mcp_server.session_manager.run():
        alice = await _register_user(client, "alice_mcp")
        bob = await _register_user(client, "bob_mcp")
        alice_hdr = _bearer(alice["access_token"])
        bob_hdr = _bearer(bob["access_token"])

        p1 = (
            await client.post("/api/v1/projects", json={"name": "Alpha Project"}, headers=alice_hdr)
        ).json()
        p2 = (
            await client.post("/api/v1/projects", json={"name": "Beta Project"}, headers=alice_hdr)
        ).json()
        _bob_p = (
            await client.post("/api/v1/projects", json={"name": "Bob Only"}, headers=bob_hdr)
        ).json()
        n1 = (
            await client.post(
                f"/api/v1/projects/{p1['id']}/nodes", json={"title": "Stage 1"}, headers=alice_hdr
            )
        ).json()

        async def _mcp_call(
            tool_name: str,
            arguments: dict[str, Any],
            token: str | None,
        ) -> Any:
            headers = {
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
            }
            if token is not None:
                headers["Authorization"] = f"Bearer {token}"
            return await client.post(
                "/mcp",
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": arguments},
                },
            )

        # 1. Missing or invalid token -> 401
        assert (await _mcp_call("whoami", {}, token=None)).status_code == 401
        assert (await _mcp_call("whoami", {}, token="plx_live_invalid")).status_code == 401

        # 2. Create a read-only, project-pinned PAT for Alice (only p1)
        ro_tok_res = await client.post(
            "/api/v1/mcp-tokens",
            json={
                "name": "ReadOnly P1",
                "scopes": ["mcp:read"],
                "project_ids": [p1["id"]],
            },
            headers=alice_hdr,
        )
        assert ro_tok_res.status_code == 201
        ro_raw = ro_tok_res.json()["raw_token"]
        ro_id = ro_tok_res.json()["id"]

        # list_projects returns ONLY p1 (not p2, not Bob's project)
        lp_res = await _mcp_call("list_projects", {}, token=ro_raw)
        assert lp_res.status_code == 200
        lp_data = lp_res.json()["result"]["structuredContent"]["result"]
        assert [p["id"] for p in lp_data] == [p1["id"]]

        # Attempting to read p2 or write to p1 is rejected with isError=True
        p2_res = await _mcp_call("get_project_roadmap", {"project_id": p2["id"]}, token=ro_raw)
        assert p2_res.status_code == 200
        assert p2_res.json()["result"]["isError"] is True

        write_blocked = await _mcp_call(
            "create_work_item",
            {"node_id": n1["id"], "title": "Should Fail"},
            token=ro_raw,
        )
        assert write_blocked.json()["result"]["isError"] is True

        # Revoking token immediately causes 401
        assert (await client.delete(f"/api/v1/mcp-tokens/{ro_id}", headers=alice_hdr)).status_code == 204
        assert (await _mcp_call("whoami", {}, token=ro_raw)).status_code == 401

        # 3. Create a Dedicated AI Agent Bot, attach to p1 with role='agent', and mint a Bot Token
        bot_res = await client.post(
            "/api/v1/agents",
            json={"username": "claude_bot", "display_name": "Claude Planner"},
            headers=alice_hdr,
        )
        assert bot_res.status_code == 201
        bot_id = bot_res.json()["id"]

        attach_res = await client.post(
            f"/api/v1/projects/{p1['id']}/members",
            json={"user_id": bot_id, "role": "agent"},
            headers=alice_hdr,
        )
        assert attach_res.status_code == 201

        bot_tok_res = await client.post(
            "/api/v1/mcp-tokens",
            json={
                "name": "Claude Bot Key",
                "actor_user_id": bot_id,
                "scopes": ["mcp:read", "mcp:write"],
            },
            headers=alice_hdr,
        )
        assert bot_tok_res.status_code == 201
        bot_raw = bot_tok_res.json()["raw_token"]

        # whoami reflects dedicated bot identity and only p1
        who_res = await _mcp_call("whoami", {}, token=bot_raw)
        who_payload = who_res.json()["result"]["structuredContent"]
        assert who_payload["username"] == "claude_bot"
        assert who_payload["actor_type"] == "agent"
        assert [p["id"] for p in who_payload["accessible_projects"]] == [p1["id"]]

        # Bot creates comment -> author_id = bot_id, author_type = 'ai_agent'
        comment_res = await _mcp_call(
            "add_comment",
            {
                "project_id": p1["id"],
                "target_type": "whiteboard_node",
                "target_id": n1["id"],
                "content": "Automated roadmap review complete.",
            },
            token=bot_raw,
        )
        comment_data = comment_res.json()["result"]["structuredContent"]
        assert comment_data["author_id"] == bot_id
        assert comment_data["author_type"] == "ai_agent"
        assert comment_data["author"]["username"] == "claude_bot"


@pytest.mark.asyncio
async def test_sse_broadcaster_isolates_events_per_user() -> None:
    """Verify EventBroadcaster only delivers project events to authorized project members."""
    hub = EventBroadcaster()
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    proj_a = str(uuid.uuid4())
    proj_b = str(uuid.uuid4())

    stream_a = hub.subscribe(user_a, [proj_a])
    stream_b = hub.subscribe(user_b, [proj_b])

    # Consume initial connected frames
    assert "connected" in await anext(stream_a)
    assert "connected" in await anext(stream_b)

    await hub.publish("work_item", "created", proj_a, "item-1")

    frame_a = await asyncio.wait_for(anext(stream_a), timeout=1.0)
    data_a = json.loads(frame_a.removeprefix("data: ").strip())
    assert data_a["project_id"] == proj_a

    # User B must NOT receive User A's project event
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(anext(stream_b), timeout=0.15)

    await stream_a.aclose()
    await stream_b.aclose()
