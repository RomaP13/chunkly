from httpx2 import AsyncClient
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import settings
from app.models import User
from app.repositories import user as user_repo
from tests.utils import DEFAULT_PASSWORD, create_user, random_email

API = f"{settings.API_V1_STR}/auth"


async def test_register(client: AsyncClient) -> None:
    r = await client.post(
        f"{API}/register",
        json={"email": random_email(), "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 201
    body = r.json()
    assert "hashed_password" not in body
    assert "password" not in body
    assert body["is_superuser"] is False


async def test_register_duplicate_email(client: AsyncClient) -> None:
    payload = {"email": random_email(), "password": DEFAULT_PASSWORD}
    assert (await client.post(f"{API}/register", json=payload)).status_code == 201
    assert (await client.post(f"{API}/register", json=payload)).status_code == 409


async def test_register_cannot_set_superuser(client: AsyncClient) -> None:
    r = await client.post(
        f"{API}/register",
        json={
            "email": random_email(),
            "password": DEFAULT_PASSWORD,
            "is_superuser": True,
        },
    )
    assert r.status_code == 201
    assert r.json()["is_superuser"] is False  # extra field is ignored


async def test_login_success(client: AsyncClient, session: AsyncSession) -> None:
    user = await create_user(session)
    r = await client.post(
        f"{API}/login",
        data={"username": user.email, "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 200
    assert r.json()["access_token"]


async def test_login_unknown_email(client: AsyncClient) -> None:
    r = await client.post(
        f"{API}/login",
        data={"username": "does-not-exist@example.com", "password": "whatever"},
    )
    assert r.status_code == 401


async def test_login_wrong_password(client: AsyncClient, user: User) -> None:
    r = await client.post(
        f"{API}/login",
        data={"username": user.email, "password": "wrong-password"},
    )
    assert r.status_code == 401


async def test_login_inactive_user(client: AsyncClient, session: AsyncSession) -> None:
    user = await create_user(session, is_active=False)
    r = await client.post(
        f"{API}/login",
        data={"username": user.email, "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 403


async def test_login_upgrades_bcrypt_hash_to_argon2(
    client: AsyncClient, session: AsyncSession
) -> None:
    email = random_email()

    # Create a bcrypt hash directly (simulating legacy password)
    bcrypt_hash = BcryptHasher().hash(DEFAULT_PASSWORD)
    assert bcrypt_hash.startswith("$2")  # bcrypt hashes start with $2

    user = await user_repo.create(session, email=email, hashed_password=bcrypt_hash)
    await session.commit()

    assert user.hashed_password.startswith("$2")

    r = await client.post(
        f"{API}/login", data={"username": email, "password": DEFAULT_PASSWORD}
    )
    assert r.status_code == 200

    await session.refresh(user)

    # Verify the hash was upgraded to argon2
    assert user.hashed_password.startswith("$argon2")

    verified, updated = security.verify_and_update(
        DEFAULT_PASSWORD, user.hashed_password
    )
    assert verified
    # Should not need another update since it's already argon2
    assert updated is None


async def test_login_keeps_argon2_hash(client: AsyncClient, user: User) -> None:
    original = user.hashed_password
    assert original.startswith("$argon2")

    r = await client.post(
        f"{API}/login", data={"username": user.email, "password": DEFAULT_PASSWORD}
    )
    assert r.status_code == 200
    assert user.hashed_password == original
