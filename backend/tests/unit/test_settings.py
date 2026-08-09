from __future__ import annotations

from pathlib import Path

from norma_search.settings import Settings


def test_settings_can_be_constructed_for_tests(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        database_url="postgresql+asyncpg://user:password@localhost:5432/norma_test",
        source_data_dir=tmp_path,
    )

    assert settings.app_env == "test"
    assert settings.database_url.endswith("/norma_test")
    assert settings.source_data_dir == tmp_path
