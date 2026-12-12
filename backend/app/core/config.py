"""Application configuration strictly loaded from environment variables (.env)."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the planX backend with no hardcoded operational defaults.

    All required operational parameters are loaded strictly from environment variables (.env).
    Optional feature credentials (Google OAuth, legacy owner bootstrap) default to empty strings
    so features remain cleanly opt-in.

    Attributes:
        database_url: Async SQLAlchemy connection string (PostgreSQL or SQLite).
        upload_dir: Filesystem directory for uploaded markdown images.
        max_upload_size_mb: Maximum allowed image upload size in megabytes.
        cors_origins: Comma-separated list of allowed frontend origins.
        mcp_allowed_hosts: Comma-separated list of allowed Host headers for FastMCP.
        log_level: Application log verbosity level.
        auth_secret_key: Secret key used for signing JWT access tokens and OAuth state cookies.
        auth_jwt_algorithm: JWT signing algorithm (e.g. 'HS256').
        auth_access_token_expire_minutes: Short-lived JWT access token TTL in minutes.
        auth_refresh_token_expire_days: Persistent refresh session TTL in days.
        auth_oauth_state_ttl_seconds: OAuth state/PKCE cookie lifetime in seconds.
        auth_cookie_secure: Whether auth cookies set the Secure flag (True behind HTTPS).
        auth_allow_signup: Whether new users can self-register via password or Google OAuth.
        frontend_url: Canonical frontend origin used for OAuth post-login redirects.
        mcp_token_prefix: Prefix for minted MCP bearer tokens (e.g. 'plx_live_').
        mcp_last_used_throttle_seconds: Minimum seconds between MCP token last_used_at DB updates.
        legacy_owner_username: Optional bootstrap username that claims legacy unowned projects.
        legacy_owner_password: Optional bootstrap password paired with legacy_owner_username.
        google_client_id: Optional Google OAuth 2.0 client ID.
        google_client_secret: Optional Google OAuth 2.0 client secret.
        google_redirect_uri: Backend callback URI registered in Google Cloud Console.
        google_allowed_domains: Optional comma-separated Google email domains whitelist.
        google_auth_url: Google OAuth 2.0 authorization endpoint URL.
        google_token_url: Google OAuth 2.0 token exchange endpoint URL.
        google_jwks_url: Google OIDC JWKS public key URL.
        google_oauth_timeout_seconds: HTTP timeout in seconds for Google token/JWKS calls.
    """

    database_url: str
    upload_dir: str
    max_upload_size_mb: int
    cors_origins: str
    mcp_allowed_hosts: str
    log_level: str

    auth_secret_key: str
    auth_jwt_algorithm: str
    auth_access_token_expire_minutes: int
    auth_refresh_token_expire_days: int
    auth_oauth_state_ttl_seconds: int
    auth_cookie_secure: bool
    auth_allow_signup: bool
    frontend_url: str

    mcp_token_prefix: str
    mcp_last_used_throttle_seconds: int

    legacy_owner_username: str = ""
    legacy_owner_password: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""
    google_allowed_domains: str = ""
    google_auth_url: str
    google_token_url: str
    google_jwks_url: str
    google_oauth_timeout_seconds: float

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list.

        Returns:
            List of allowed origin URLs.
        """
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def mcp_allowed_host_list(self) -> List[str]:
        """Parse comma-separated allowed Host headers for FastMCP DNS rebinding protection.

        Returns:
            List of allowed Host header patterns (e.g. 'api-planx.go2future.site', 'localhost:*').
        """
        return [host.strip() for host in self.mcp_allowed_hosts.split(",") if host.strip()]

    @property
    def upload_path(self) -> Path:
        """Resolve upload directory as a Path object.

        Returns:
            Filesystem Path pointing to the upload directory.
        """
        return Path(self.upload_dir)

    @property
    def max_upload_bytes(self) -> int:
        """Compute maximum upload size in bytes.

        Returns:
            Maximum permitted file size in bytes.
        """
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def google_oauth_enabled(self) -> bool:
        """Return whether Google OAuth 2.0 login is configured and active.

        Returns:
            True when client ID, client secret, and redirect URI are all non-empty.
        """
        return bool(
            self.google_client_id.strip()
            and self.google_client_secret.strip()
            and self.google_redirect_uri.strip()
        )

    @property
    def google_allowed_domain_list(self) -> List[str]:
        """Parse comma-separated allowed Google email domains in lowercase.

        Returns:
            List of allowed domains (empty means all Google accounts allowed).
        """
        return [
            domain.strip().lower()
            for domain in self.google_allowed_domains.split(",")
            if domain.strip()
        ]

    @property
    def normalized_frontend_url(self) -> str:
        """Return canonical frontend base URL without trailing slash.

        Returns:
            Frontend base URL string.
        """
        return self.frontend_url.strip().rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance validated strictly from environment variables.

    Returns:
        Singleton Settings configuration object.
    """
    return Settings()  # type: ignore[call-arg]
