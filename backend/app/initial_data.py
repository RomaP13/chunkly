import asyncio

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.exceptions import EmailAlreadyExistsError
from app.db.session import check_db, engine, get_session_context
from app.repositories import user as user_repo
from app.schemas.user import UserCreate
from app.services import user as user_service

MAX_TRIES = 30
WAIT_SECONDS = 2


async def wait_for_db() -> None:
    for _ in range(1, MAX_TRIES + 1):
        try:
            await asyncio.wait_for(check_db(), timeout=2)
            return
        except SQLAlchemyError, TimeoutError:
            await asyncio.sleep(WAIT_SECONDS)

    msg = "database dit not become ready"
    raise RuntimeError(msg)


async def create_first_superuser() -> None:
    async with get_session_context() as session:
        if await user_repo.get_by_email(session, settings.FIRST_SUPERUSER) is not None:
            return
        try:  # noqa: SIM105
            await user_service.create_user(
                session,
                UserCreate(
                    email=settings.FIRST_SUPERUSER,
                    password=settings.FIRST_SUPERUSER_PASSWORD,
                    is_superuser=True,
                ),
            )
        except EmailAlreadyExistsError:
            # log
            pass


async def main() -> None:
    try:
        await wait_for_db()
        await create_first_superuser()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
