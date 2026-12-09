from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import SessionDep
from app.core import security
from app.schemas.auth import Token
from app.schemas.user import UserRead, UserRegister
from app.services import auth as auth_service
from app.services import user as user_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(session: SessionDep, user_in: UserRegister) -> UserRead:
    user = await user_service.register_user(session, user_in)
    return UserRead.model_validate(user)


@router.post("/login")
async def login(
    session: SessionDep, form: Annotated[OAuth2PasswordRequestForm, Depends()]
) -> Token:
    # OAuth2 forms call the field "username"; we put the email in it
    user = await auth_service.authenticate(session, form.username, form.password)
    return Token(access_token=security.create_access_token(str(user.id)))
