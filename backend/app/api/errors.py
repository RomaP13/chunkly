from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core import exceptions as domain

STATUS_BY_ERROR: dict[type[domain.AppError], int] = {
    domain.EmailAlreadyExistsError: status.HTTP_409_CONFLICT,
    domain.InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    domain.InactiveUserError: status.HTTP_403_FORBIDDEN,
    domain.UserNotFoundError: status.HTTP_404_NOT_FOUND,
    domain.IncorrectPasswordError: status.HTTP_400_BAD_REQUEST,
    domain.SamePasswordError: status.HTTP_400_BAD_REQUEST,
    domain.InsufficientPrivilegesError: status.HTTP_403_FORBIDDEN,
    domain.SuperuserCannotDeleteSelfError: status.HTTP_403_FORBIDDEN,
}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(domain.AppError)
    async def handle_app_error(_: Request, error: domain.AppError) -> JSONResponse:
        status_code = STATUS_BY_ERROR.get(type(error), 400)
        headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
        return JSONResponse(
            {"detail": str(error)}, status_code=status_code, headers=headers
        )
