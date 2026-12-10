from httpx2 import AsyncClient

from app.core.config import settings

API = f"{settings.API_V1_STR}/health"


async def test_health(client: AsyncClient) -> None:
    r = await client.get(f"{API}/")
    assert r.status_code == 200
    assert r.json()["environment"] == "test"


async def test_live(client: AsyncClient) -> None:
    r = await client.get(f"{API}/live")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_ready(client: AsyncClient) -> None:
    r = await client.get(f"{API}/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
