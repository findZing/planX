"""Async SQLAlchemy engine, declarative Base, and lazy session factory."""

from collections.abc import AsyncGenerator
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models in planX."""


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    """Create and cache the async SQLAlchemy engine using runtime Settings.

    Returns:
        Configured AsyncEngine instance.
    """
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_pre_ping=True,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Create and cache the async session maker bound to the runtime engine.

    Returns:
        Configured async_sessionmaker factory.
    """
    return async_sessionmaker(
        bind=get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


def AsyncSessionLocal() -> AsyncSession:
    """Instantiate a new AsyncSession from the runtime session factory.

    Returns:
        New AsyncSession context manager.
    """
    return get_session_factory()()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session per FastAPI request.

    Yields:
        Active AsyncSession that rolls back on unhandled exceptions.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
