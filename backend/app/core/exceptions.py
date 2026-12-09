class AppError(Exception):
    message = "Application error"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)


class EmailAlreadyExistsError(AppError):
    message = "A user with this email already exists"


class InvalidCredentialsError(AppError):
    message = "Incorrect email or password"


class InactiveUserError(AppError):
    message = "Inactive user"


class UserNotFoundError(AppError):
    message = "User not found"


class IncorrectPasswordError(AppError):
    message = "Incorrect password"


class SamePasswordError(AppError):
    message = "New password cannot be the same as the current one"


class InsufficientPrivilegesError(AppError):
    message = "The user doesn't have enough privileges"


class SuperuserCannotDeleteSelfError(AppError):
    message = "Superusers are not allowed to delete themselves"
