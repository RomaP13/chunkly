import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUser, SessionDep, SuperuserDep
from app.schemas.user import (
    UserCreate,
    UserRead,
    UsersRead,
    UserUpdate,
    UserUpdateMe,
    UserUpdatePassword,
)
from app.services import user as user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(
    session: SessionDep, _: SuperuserDep, user_in: UserCreate
) -> UserRead:
    user = await user_service.create_user(session, user_in)
    return UserRead.model_validate(user)


@router.get("/")
async def read_users(
    session: SessionDep,
    _: SuperuserDep,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> UsersRead:
    users, count = await user_service.list_users(session, skip=skip, limit=limit)
    return UsersRead(data=[UserRead.model_validate(u) for u in users], count=count)


# ---- "me" routes must be declared BEFORE /{user_id}, or "me" is parsed as a UUID ----


@router.get("/me")
async def read_me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)


@router.patch("/me")
async def update_me(
    session: SessionDep, current_user: CurrentUser, user_in: UserUpdateMe
) -> UserRead:
    user = await user_service.update_user(session, current_user, user_in)
    return UserRead.model_validate(user)


@router.patch("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def update_my_password(
    session: SessionDep, current_user: CurrentUser, body: UserUpdatePassword
) -> Response:
    await user_service.change_password(
        session,
        current_user,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(session: SessionDep, current_user: CurrentUser) -> Response:
    await user_service.delete_user(session, current_user, actor=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- by id ----


@router.get("/{user_id}")
async def read_user(
    session: SessionDep, current_user: CurrentUser, user_id: uuid.UUID
) -> UserRead:
    user = await user_service.get_user_as(session, current_user, user_id)
    return UserRead.model_validate(user)


@router.patch("/{user_id}")
async def update_user(
    session: SessionDep, _: SuperuserDep, user_id: uuid.UUID, user_in: UserUpdate
) -> UserRead:
    user = await user_service.get_user(session, user_id)
    user = await user_service.update_user(session, user, user_in)
    return UserRead.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    session: SessionDep, current_user: SuperuserDep, user_id: uuid.UUID
) -> Response:
    user = await user_service.get_user(session, user_id)
    await user_service.delete_user(session, user, actor=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
