from typing import Literal

from pydantic import BaseModel


class HealthInfo(BaseModel):
    name: str
    version: str
    environment: Literal["test", "development", "staging", "production"]


class HealthCheck(BaseModel):
    status: str
    database: str | None = None
