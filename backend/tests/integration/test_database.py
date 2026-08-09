from __future__ import annotations

import os

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.mark.integration
@pytest.mark.asyncio
async def test_database_has_vector_extension() -> None:
    database_url = os.getenv("NORMA_TEST_DATABASE_URL")
    if database_url is None:
        pytest.skip("Set NORMA_TEST_DATABASE_URL to run PostgreSQL integration tests.")

    engine = create_async_engine(database_url)
    try:
        async with engine.connect() as connection:
            result = await connection.scalar(
                text("select extname from pg_extension where extname = 'vector'")
            )
    finally:
        await engine.dispose()

    assert result == "vector"
