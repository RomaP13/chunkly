import uuid
from collections.abc import AsyncIterator

import pytest
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_session
from app.main import app
from app.models import User
from tests.utils import bearer, create_user


@pytest.fixture(scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    base_url = make_url(str(settings.DATABASE_URL))
    test_db = f"test_{uuid.uuid4().hex}"

    # Maintenance connection to the built-in "postgres" database.
    # AUTOCOMMIT allows CREATE/DROP DATABASE.
    admin = create_async_engine(
        base_url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        poolclass=NullPool,
    )
    async with admin.connect() as conn:
        await conn.execute(text(f'CREATE DATABASE "{test_db}"'))

    engine = create_async_engine(base_url.set(database=test_db), poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()
    async with admin.connect() as conn:
        await conn.execute(text(f'DROP DATABASE "{test_db}" WITH (FORCE)'))
    await admin.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Every test runs inside a transaction that is rolled back at the end."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        ) as session:
            yield session
        await transaction.rollback()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c
        app.dependency_overrides.clear()


@pytest.fixture
async def user(session: AsyncSession) -> User:
    return await create_user(session)


@pytest.fixture
async def superuser(session: AsyncSession) -> User:
    return await create_user(session, is_superuser=True)


@pytest.fixture
def user_headers(user: User) -> dict[str, str]:
    return bearer(user.id)


@pytest.fixture
def superuser_headers(superuser: User) -> dict[str, str]:
    return bearer(superuser.id)
