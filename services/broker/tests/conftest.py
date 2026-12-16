
import asyncio
import sys
from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.db.session import get_db_session
from app.main import app
from app.models import Job, JobAttempt


# Psycopg async mode requires SelectorEventLoop on native Windows.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )


# Always connect to the test database, never the development database.
test_database_url = settings.database_url.set(
    database="job_platform_test"
)

test_engine = create_async_engine(
    test_database_url,
    pool_pre_ping=True,
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def clear_test_data() -> None:
    async with test_engine.begin() as connection:
        await connection.execute(delete(JobAttempt))
        await connection.execute(delete(Job))


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await clear_test_data()

    async def override_get_db_session() -> AsyncIterator[AsyncSession]:
        async with TestSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_get_db_session

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await clear_test_data()
