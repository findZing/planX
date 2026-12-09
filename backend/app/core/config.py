"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the planX backend.

    Attributes:
        database_url: Async SQLAlchemy connection string (PostgreSQL or SQLite).
        upload_dir: Filesystem directory for uploaded markdown images.
        max_upload_size_mb: Maximum allowed image upload size in megabytes.
        cors_origins: Comma-separated list of allowed frontend origins.
        log_level: Application log verbosity level.
    """

    database_url: str = "postgresql+asyncpg://planx:planx_dev_password@localhost:5432/planx"
    upload_dir: str = "/data/uploads"
    max_upload_size_mb: int = 10
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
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
    """Return cached Settings instance.

    Returns:
        Singleton Settings configuration object.
    """
    return Settings()
