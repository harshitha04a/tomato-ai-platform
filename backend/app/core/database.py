
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


def _normalize_asyncpg_url(database_url: str) -> URL:
    url = make_url(database_url)
    if url.drivername == "postgresql+asyncpg":
        query = dict(url.query)
        sslmode = query.pop("sslmode", None)
        if sslmode is not None:
            query.setdefault("ssl", sslmode)
        query.pop("channel_binding", None)
        if query != dict(url.query):
            url = url.set(query=query)
    return url


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


engine = create_async_engine(
    _normalize_asyncpg_url(settings.database_url),
    echo=settings.database_echo or (
        settings.debug and settings.app_env == "development"
    ),
    pool_pre_ping=True,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide one database session per request."""

    async with AsyncSessionLocal() as session:
        yield session


async def close_database() -> None:
    """Dispose of the database connection pool."""

    await engine.dispose()
