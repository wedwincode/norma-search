from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient, Response

from norma_search.main import create_app


def test_fastapi_application_can_be_created() -> None:
    app = create_app()

    assert app.title == "norma-search"


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok() -> None:
    transport = ASGITransport(app=create_app())

    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response: Response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
