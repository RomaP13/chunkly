import asyncio
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import InactiveUserError, InvalidCredentialsError
from app.models.user import User
from app.repositories import user as user_repo

# Dummy hash to use for timing attack prevention when user is not found
# This is an Argon2 hash of a random password, used to ensure constant-time comparison
DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"


async def authenticate(session: AsyncSession, email: str, password: str) -> User:
    user = await user_repo.get_by_email(session, email)
    if user is None:
        await asyncio.to_thread(
            security.verify_password, password, DUMMY_HASH
        )  # equalize timing
        raise InvalidCredentialsError

    verified, new_hash = await asyncio.to_thread(
        security.verify_and_update, password, user.hashed_password
    )
    if not verified:
        raise InvalidCredentialsError
    if not user.is_active:
        raise InactiveUserError

    if new_hash:
        user.hashed_password = new_hash
    user.last_login_at = datetime.now(UTC)
    await session.commit()
    return user
