"""Application configuration strictly loaded from environment variables (.env)."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the planX backend with no hardcoded defaults.

    Attributes:
        database_url: Async SQLAlchemy connection string (PostgreSQL or SQLite).
        upload_dir: Filesystem directory for uploaded markdown images.
        max_upload_size_mb: Maximum allowed image upload size in megabytes.
        cors_origins: Comma-separated list of allowed frontend origins.
        mcp_allowed_hosts: Comma-separated list of allowed Host headers for FastMCP.
        log_level: Application log verbosity level.
    """

    database_url: str
    upload_dir: str
    max_upload_size_mb: int
    cors_origins: str
    mcp_allowed_hosts: str
    log_level: str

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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance validated strictly from environment variables.

    Returns:
        Singleton Settings configuration object.
    """
    return Settings()  # type: ignore[call-arg]
