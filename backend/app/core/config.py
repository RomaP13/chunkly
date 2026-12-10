from typing import Literal

from pydantic import (
    EmailStr,
    PostgresDsn,
    computed_field,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings.

    Loads values from `.env` file.

    Sections:
    - Core
    - Security & Auth
    - Database (PostgreSQL)
    - API & Frontend
    - First superuser
    - Computed fields
    """

    model_config = SettingsConfigDict(
        # Use top level .env file (one level above ./backend/)
        env_file="../.env",
        env_ignore_empty=True,
        extra="ignore",
    )

    # --- Core ---

    PROJECT_NAME: str
    """Project name"""

    VERSION: str = "0.1.0"
    """Project version"""

    ENVIRONMENT: Literal["test", "development", "staging", "production"] = "development"
    """Runtime environment"""

    # --- Security & Auth ---

    SECRET_KEY: str
    """Secret key for JWT / sessions"""

    ALGORITHM: str = "HS256"
    """JWT signing algorithm"""

    ACCESS_TOKEN_EXPIRE: int = 60 * 15  # 60s * 15m = 15 minutes
    """JWT access token expiration time (in seconds)"""

    REFRESH_TOKEN_EXPIRE: int = 60 * 60 * 24  # 60s * 60m * 24h = 1 day
    """JWT refresh token expiration time (in seconds)"""

    # --- Database (PostgreSQL) ---

    POSTGRES_HOST: str
    """PostgreSQL server hostname"""

    POSTGRES_PORT: int
    """PostgreSQL server port"""

    POSTGRES_USER: str
    """PostgreSQL username"""

    POSTGRES_PASSWORD: str
    """PostgreSQL password"""

    POSTGRES_DB: str
    """PostgreSQL database name"""

    # --- API & Frontend ---

    API_V1_STR: str = "/api/v1"
    """API path prefix"""

    FRONTEND_HOST: str = "http://localhost:5173"
    """Allowed frontend origin (CORS)"""

    # --- First superuser ---

    FIRST_SUPERUSER: EmailStr
    """Superuser email"""

    FIRST_SUPERUSER_PASSWORD: str
    """Superuser password"""

    # --- Computed fields ---

    @computed_field
    @property
    def DATABASE_URL(self) -> PostgresDsn:  # noqa: N802
        """Async database URL for SQLAlchemy (postgresql+asyncpg)."""
        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )


settings = Settings()  # type: ignore # ty: ignore[unused-ignore-comment]
