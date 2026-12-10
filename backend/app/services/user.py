import asyncio
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import (
    EmailAlreadyExistsError,
    IncorrectPasswordError,
    InsufficientPrivilegesError,
    SamePasswordError,
    SuperuserCannotDeleteSelfError,
    UserNotFoundError,
)
from app.models.user import User
from app.repositories import user as user_repo
from app.schemas.user import UserCreate, UserRegister, UserUpdate, UserUpdateMe


async def _create(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    full_name: str | None,
    is_active: bool = True,
    is_superuser: bool = False,
) -> User:
    try:
        user = await user_repo.create(
            session,
            email=email.lower(),
            hashed_password=await asyncio.to_thread(security.hash_password, password),
            full_name=full_name,
            is_active=is_active,
            is_superuser=is_superuser,
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise EmailAlreadyExistsError from None
    await session.refresh(user)  # loads server defaults such as created_at
    return user


async def register_user(session: AsyncSession, data: UserRegister) -> User:
    return await _create(
        session, email=data.email, full_name=data.full_name, password=data.password
    )


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    return await _create(
        session,
        email=data.email,
        full_name=data.full_name,
        password=data.password,
        is_active=data.is_active,
        is_superuser=data.is_superuser,
    )


async def get_user(session: AsyncSession, user_id: uuid.UUID) -> User:
    user = await user_repo.get_by_id(session, user_id)
    if user is None:
        raise UserNotFoundError
    return user


async def get_user_as(session: AsyncSession, actor: User, user_id: uuid.UUID) -> User:
    """User may read themselves, but only superuser may read others."""
    if actor.id == user_id:
        return actor
    if not actor.is_superuser:
        raise InsufficientPrivilegesError
    return await get_user(session, user_id)


async def list_users(
    session: AsyncSession, *, skip: int, limit: int
) -> tuple[list[User], int]:
    users = await user_repo.list_all(session, skip=skip, limit=limit)
    return users, await user_repo.count(session)


async def update_user(
    session: AsyncSession, user: User, data: UserUpdate | UserUpdateMe
) -> User:
    ignore_none_fields = ("email", "password", "is_active", "is_superuser")

    changes = data.model_dump(exclude_unset=True)  # only fields the client sent
    for field in ignore_none_fields:
        if field in changes and changes[field] is None:
            changes.pop(field)

    if "email" in changes:
        changes["email"] = changes["email"].lower()
    if "password" in changes:
        user.hashed_password = await asyncio.to_thread(
            security.hash_password, changes.pop("password")
        )
    for field, value in changes.items():
        setattr(user, field, value)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise EmailAlreadyExistsError from None
    return user


async def change_password(
    session: AsyncSession, user: User, *, current_password: str, new_password: str
) -> None:
    if not await asyncio.to_thread(
        security.verify_password, current_password, user.hashed_password
    ):
        raise IncorrectPasswordError
    if current_password == new_password:
        raise SamePasswordError
    user.hashed_password = await asyncio.to_thread(security.hash_password, new_password)
    await session.commit()


async def delete_user(session: AsyncSession, user: User, *, actor: User) -> None:
    if user.id == actor.id and actor.is_superuser:
        raise SuperuserCannotDeleteSelfError
    await user_repo.delete(session, user)
    await session.commit()
