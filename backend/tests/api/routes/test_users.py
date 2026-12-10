import uuid

from httpx2 import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import settings
from app.models import User
from app.repositories import user as user_repo
from tests.utils import DEFAULT_PASSWORD, create_user, random_email

API = f"{settings.API_V1_STR}/users"

# ---------- create (superuser) ----------


async def test_create_user(
    client: AsyncClient,
    session: AsyncSession,
    superuser_headers: dict[str, str],
) -> None:
    email = random_email()
    r = await client.post(
        f"{API}/",
        headers=superuser_headers,
        json={"email": email, "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 201
    assert r.json()["email"] == email

    db_user = await user_repo.get_by_email(session, email)
    assert db_user is not None
    assert db_user.hashed_password != DEFAULT_PASSWORD


async def test_create_user_existing_email(
    client: AsyncClient, superuser_headers: dict[str, str], user: User
) -> None:
    r = await client.post(
        f"{API}/",
        headers=superuser_headers,
        json={"email": user.email, "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 409
    assert "hashed_password" not in r.json()


async def test_create_user_by_normal_user(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    r = await client.post(
        f"{API}/",
        headers=user_headers,
        json={"email": random_email(), "password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 403


# ---------- list ----------


async def test_list_users(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    await create_user(session)
    await create_user(session)

    r = await client.get(f"{API}/", headers=superuser_headers)
    body = r.json()
    assert r.status_code == 200
    assert body["count"] >= 3  # two above + the superuser
    assert len(body["data"]) == body["count"]
    assert all("email" in u and "hashed_password" not in u for u in body["data"])


async def test_list_users_pagination(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    await create_user(session)
    r = await client.get(f"{API}/?skip=0&limit=1", headers=superuser_headers)
    body = r.json()
    assert len(body["data"]) == 1
    assert body["count"] >= 2  # count ignores skip/limit


async def test_list_users_invalid_limit(
    client: AsyncClient, superuser_headers: dict[str, str]
) -> None:
    r = await client.get(f"{API}/?limit=1000", headers=superuser_headers)
    assert r.status_code == 422


async def test_list_users_normal_user(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    assert (await client.get(f"{API}/", headers=user_headers)).status_code == 403


# ---------- me ----------


async def test_read_me_superuser(
    client: AsyncClient, superuser: User, superuser_headers: dict[str, str]
) -> None:
    r = await client.get(f"{API}/me", headers=superuser_headers)
    me = r.json()
    assert r.status_code == 200
    assert me["is_active"] is True
    assert me["is_superuser"] is True
    assert me["email"] == superuser.email


async def test_read_me_normal_user(
    client: AsyncClient, user: User, user_headers: dict[str, str]
) -> None:
    r = await client.get(f"{API}/me", headers=user_headers)
    me = r.json()
    assert me["is_superuser"] is False
    assert me["email"] == user.email


async def test_me_requires_token(client: AsyncClient) -> None:
    assert (await client.get(f"{API}/me")).status_code == 401


async def test_update_me(
    client: AsyncClient, session: AsyncSession, user_headers: dict[str, str]
) -> None:
    new_email = random_email()
    r = await client.patch(
        f"{API}/me",
        headers=user_headers,
        json={"full_name": "Updated Name", "email": new_email},
    )
    assert r.status_code == 200
    assert r.json()["email"] == new_email
    assert r.json()["full_name"] == "Updated Name"

    db_user = await user_repo.get_by_email(session, new_email)
    assert db_user is not None
    assert db_user.full_name == "Updated Name"


async def test_update_me_cannot_escalate(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    r = await client.patch(
        f"{API}/me", headers=user_headers, json={"is_superuser": True}
    )
    assert r.status_code == 200
    assert r.json()["is_superuser"] is False  # field is not in UserUpdateMe


async def test_update_me_email_exists(
    client: AsyncClient, session: AsyncSession, user_headers: dict[str, str]
) -> None:
    other = await create_user(session)
    r = await client.patch(
        f"{API}/me", headers=user_headers, json={"email": other.email}
    )
    assert r.status_code == 409


async def test_update_me_password(
    client: AsyncClient, session: AsyncSession, user: User, user_headers: dict[str, str]
) -> None:
    new_password = "new-password-12345"
    r = await client.patch(
        f"{API}/me/password",
        headers=user_headers,
        json={"current_password": DEFAULT_PASSWORD, "new_password": new_password},
    )
    assert r.status_code == 204

    db_user = await user_repo.get_by_id(session, user.id)
    assert db_user is not None
    assert security.verify_password(new_password, db_user.hashed_password)
    assert not security.verify_password(DEFAULT_PASSWORD, db_user.hashed_password)


async def test_update_me_password_then_login(
    client: AsyncClient, user: User, user_headers: dict[str, str]
) -> None:
    new_password = "new-password-12345"
    await client.patch(
        f"{API}/me/password",
        headers=user_headers,
        json={"current_password": DEFAULT_PASSWORD, "new_password": new_password},
    )
    r = await client.post(
        "/api/v1/auth/login", data={"username": user.email, "password": new_password}
    )
    assert r.status_code == 200


async def test_update_me_password_incorrect_current(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    r = await client.patch(
        f"{API}/me/password",
        headers=user_headers,
        json={
            "current_password": "wrong-password",
            "new_password": "new-password-12345",
        },
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "Incorrect password"


async def test_update_me_password_same_password(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    r = await client.patch(
        f"{API}/me/password",
        headers=user_headers,
        json={"current_password": DEFAULT_PASSWORD, "new_password": DEFAULT_PASSWORD},
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "New password cannot be the same as the current one"


async def test_delete_me(
    client: AsyncClient, session: AsyncSession, user: User, user_headers: dict[str, str]
) -> None:
    user_id = user.id
    r = await client.delete(f"{API}/me", headers=user_headers)
    assert r.status_code == 204
    assert await user_repo.get_by_id(session, user_id) is None


async def test_delete_me_as_superuser(
    client: AsyncClient, superuser_headers: dict[str, str]
) -> None:
    r = await client.delete(f"{API}/me", headers=superuser_headers)
    assert r.status_code == 403


async def test_deleted_user_token_stops_working(
    client: AsyncClient, user: User, user_headers: dict[str, str]
) -> None:
    _ = user
    await client.delete(f"{API}/me", headers=user_headers)
    r = await client.get(f"{API}/me", headers=user_headers)
    assert r.status_code == 401


# ---------- by id ----------


async def test_read_user_as_superuser(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    other = await create_user(session)
    r = await client.get(f"{API}/{other.id}", headers=superuser_headers)
    assert r.status_code == 200
    assert r.json()["email"] == other.email


async def test_read_user_not_found_as_superuser(
    client: AsyncClient, superuser_headers: dict[str, str]
) -> None:
    r = await client.get(f"{API}/{uuid.uuid4()}", headers=superuser_headers)
    assert r.status_code == 404
    assert r.json() == {"detail": "User not found"}


async def test_read_self_by_id(
    client: AsyncClient, user: User, user_headers: dict[str, str]
) -> None:
    r = await client.get(f"{API}/{user.id}", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["email"] == user.email


async def test_read_other_user_forbidden(
    client: AsyncClient, session: AsyncSession, user_headers: dict[str, str]
) -> None:
    other = await create_user(session)
    r = await client.get(f"{API}/{other.id}", headers=user_headers)
    assert r.status_code == 403
    assert r.json() == {"detail": "The user doesn't have enough privileges"}


async def test_read_nonexistent_user_forbidden_not_404(
    client: AsyncClient, user_headers: dict[str, str]
) -> None:
    # a normal user can't probe which ids exist
    r = await client.get(f"{API}/{uuid.uuid4()}", headers=user_headers)
    assert r.status_code == 403


# ---------- update by id (superuser) ----------


async def test_update_user(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    target = await create_user(session)
    r = await client.patch(
        f"{API}/{target.id}", headers=superuser_headers, json={"full_name": "New Name"}
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "New Name"

    db_user = await user_repo.get_by_id(session, target.id)
    assert db_user is not None
    assert db_user.full_name == "New Name"


async def test_update_user_not_found(
    client: AsyncClient, superuser_headers: dict[str, str]
) -> None:
    r = await client.patch(
        f"{API}/{uuid.uuid4()}", headers=superuser_headers, json={"full_name": "x"}
    )
    assert r.status_code == 404


async def test_update_user_email_exists(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    target = await create_user(session)
    other = await create_user(session)
    r = await client.patch(
        f"{API}/{target.id}", headers=superuser_headers, json={"email": other.email}
    )
    assert r.status_code == 409


async def test_update_user_by_normal_user(
    client: AsyncClient, session: AsyncSession, user_headers: dict[str, str]
) -> None:
    target = await create_user(session)
    r = await client.patch(
        f"{API}/{target.id}", headers=user_headers, json={"full_name": "x"}
    )
    assert r.status_code == 403


# ---------- delete by id (superuser) ----------


async def test_delete_user(
    client: AsyncClient, session: AsyncSession, superuser_headers: dict[str, str]
) -> None:
    target = await create_user(session)
    target_id = target.id
    r = await client.delete(f"{API}/{target_id}", headers=superuser_headers)
    assert r.status_code == 204
    assert await user_repo.get_by_id(session, target_id) is None


async def test_delete_user_not_found(
    client: AsyncClient, superuser_headers: dict[str, str]
) -> None:
    r = await client.delete(f"{API}/{uuid.uuid4()}", headers=superuser_headers)
    assert r.status_code == 404


async def test_delete_self_by_id_as_superuser(
    client: AsyncClient, superuser: User, superuser_headers: dict[str, str]
) -> None:
    r = await client.delete(f"{API}/{superuser.id}", headers=superuser_headers)
    assert r.status_code == 403


async def test_delete_user_by_normal_user(
    client: AsyncClient, session: AsyncSession, user_headers: dict[str, str]
) -> None:
    target = await create_user(session)
    r = await client.delete(f"{API}/{target.id}", headers=user_headers)
    assert r.status_code == 403
