import asyncio

from fastapi import APIRouter, Response, status
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.session import check_db
from app.schemas.health import HealthCheck, HealthInfo

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health() -> HealthInfo:
    """Application information endpoint."""
    return HealthInfo(
        name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
    )


@router.get("/live")
async def live() -> HealthCheck:
    """Check if the app is running."""
    return HealthCheck(status="ok")


@router.get("/ready")
async def ready(response: Response) -> HealthCheck:
    """Check if the app can handle traffic."""
    try:
        await asyncio.wait_for(check_db(), timeout=2)
    except SQLAlchemyError, TimeoutError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthCheck(status="unavailable", database="unavailable")

    return HealthCheck(status="ok", database="ok")
