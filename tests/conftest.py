from typing import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)
from testcontainers.community.postgres import PostgresContainer

import src.db.models  # noqa: F401  registers all tables
import src.db.models.user_region  # noqa: F401
from src.db.models.base import Base


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    """Start Postgres in Docker once per test run."""
    container = PostgresContainer("postgres:17", driver="asyncpg")
    try:
        container.start()
    except Exception as e:
        pytest.skip(f"Docker not available: {e}")
    yield container.get_connection_url()
    container.stop()


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
    """Engine with all tables created."""
    engine = create_async_engine(postgres_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(loop_scope="session")
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Session whose changes are undone after each test."""
    async with engine.connect() as conn:
        transaction = await conn.begin()
        session = AsyncSession(
            bind=conn,
            join_transaction_mode="create_savepoint",  # commits undone too
            expire_on_commit=False,
        )
        yield session
        await session.close()
        await transaction.rollback()
