from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "norma-search"
    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://norma:norma@localhost:5432/norma_search"
    source_data_dir: Path = Path("data/sources")

    yandex_cloud_folder_id: str | None = None
    yandex_api_key: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_prefix="NORMA_",
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
