import asyncio
import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

os.environ.setdefault(
    "CHILD_TOKEN_SECRET", "test-secret-key-for-pytest-only-32bytes-min"
)
os.environ.setdefault("FALLBACK_CACHE_TTL", "300")
os.environ.setdefault("FALLBACK_CACHE_MAX_SIZE", "200")
os.environ.setdefault("CHAT_RATE_LIMIT", "1000/minute")

from app.config import settings
from app.database import Base
from app.models import (  # noqa: F401
    Assignment,
    AssignmentTask,
    ChatSession,
    Child,
    Message,
    User,
)


def _test_database_url() -> str:
    return os.getenv("TEST_DATABASE_URL", settings.database_url)


async def _wait_for_database(url: str, attempts: int = 15, delay: float = 1.0):
    last_error: Exception | None = None
    for _ in range(attempts):
        engine = create_async_engine(url)
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await engine.dispose()
            return
        except Exception as exc:
            last_error = exc
            await engine.dispose()
            await asyncio.sleep(delay)
    pytest.skip(f"PostgreSQL unavailable after {attempts} attempts: {last_error}")


@pytest.fixture(scope="session")
async def db_engine():
    url = _test_database_url()
    await _wait_for_database(url)

    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:
        await engine.dispose()
        pytest.skip(f"Failed to prepare test database: {exc}")

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine):
    async with AsyncSession(db_engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture(autouse=True)
async def cleanup_tables(db_engine):
    yield
    async with db_engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())
