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
