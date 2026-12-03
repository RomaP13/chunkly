from fastapi import APIRouter

from app.schemas.health import HealthCheck

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> HealthCheck:
    """Check if the app is running.

    Returns:
        HealthCheck: Returns a JSON response with the health status
    """
    return HealthCheck(status="ok")


@router.get("/ready")
async def ready() -> HealthCheck:
    """Check if the app can handle traffic.

    Returns:
        HealthCheck: Returns a JSON response with the health status
    """
    # try:
    #     await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=2)
    #     pass
    # except Exception:
    #     response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    #     return HealthCheck(status="unavailable")

    return HealthCheck(status="ok")
