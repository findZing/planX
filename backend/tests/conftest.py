"""Pytest bootstrap supplying isolated test environment variables before app imports."""

from __future__ import annotations

import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("UPLOAD_DIR", os.path.join(tempfile.gettempdir(), "planx_test_uploads"))
os.environ.setdefault("MAX_UPLOAD_SIZE_MB", "10")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("MCP_ALLOWED_HOSTS", "localhost:*,127.0.0.1:*")
os.environ.setdefault("LOG_LEVEL", "INFO")
os.environ.setdefault(
    "AUTH_SECRET_KEY",
    "test-only-auth-secret-key-with-sufficient-entropy-32-bytes",
)
os.environ.setdefault("AUTH_JWT_ALGORITHM", "HS256")
os.environ.setdefault("AUTH_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("AUTH_REFRESH_TOKEN_EXPIRE_DAYS", "14")
os.environ.setdefault("AUTH_OAUTH_STATE_TTL_SECONDS", "300")
os.environ.setdefault("AUTH_COOKIE_SECURE", "false")
os.environ.setdefault("AUTH_ALLOW_SIGNUP", "true")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("MCP_TOKEN_PREFIX", "plx_live_")
os.environ.setdefault("MCP_LAST_USED_THROTTLE_SECONDS", "60")
os.environ.setdefault("LEGACY_OWNER_USERNAME", "")
os.environ.setdefault("LEGACY_OWNER_PASSWORD", "")
os.environ.setdefault("GOOGLE_CLIENT_ID", "")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "")
os.environ.setdefault("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/v1/auth/google/callback")
os.environ.setdefault("GOOGLE_ALLOWED_DOMAINS", "")
os.environ.setdefault("GOOGLE_AUTH_URL", "https://accounts.google.com/o/oauth2/v2/auth")
os.environ.setdefault("GOOGLE_TOKEN_URL", "https://oauth2.googleapis.com/token")
os.environ.setdefault("GOOGLE_JWKS_URL", "https://www.googleapis.com/oauth2/v3/certs")
os.environ.setdefault("GOOGLE_OAUTH_TIMEOUT_SECONDS", "15")
