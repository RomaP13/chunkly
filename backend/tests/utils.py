import random
import string
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.models import User
from app.schemas.user import UserCreate
from app.services import user as user_service

DEFAULT_PASSWORD = "password12345"


def random_lower_string() -> str:
    return "".join(random.choices(string.ascii_lowercase, k=32))


def random_email() -> str:
    return f"{random_lower_string()}@{random_lower_string()}.com"


def bearer(user_id: uuid.UUID) -> dict[str, str]:
    token = security.create_access_token(str(user_id))
    return {"Authorization": f"Bearer {token}"}


async def create_user(
    session: AsyncSession,
    *,
    email: str | None = None,
    password: str = DEFAULT_PASSWORD,
    is_superuser: bool = False,
    is_active: bool = True,
) -> User:
    return await user_service.create_user(
        session,
        UserCreate(
            email=email or random_email(),
            password=password,
            is_superuser=is_superuser,
            is_active=is_active,
        ),
    )
