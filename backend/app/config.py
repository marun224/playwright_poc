"""App settings, read from environment variables (prefix LF_) and the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LF_", env_file=REPO_ROOT / ".env", extra="ignore")

    app_name: str = "LeaseFlow Lite"
    database_url: str = f"sqlite:///{(REPO_ROOT / 'leaseflow.db').as_posix()}"
    secret_key: str = "change-me-dev-only"
    enable_test_api: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
