import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Token(BaseModel):
    """Standard successful login response containing access token."""

    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Content of JWT token."""

    sub: uuid.UUID
    type: Literal["access"]
    exp: datetime

    model_config = ConfigDict(extra="ignore")
