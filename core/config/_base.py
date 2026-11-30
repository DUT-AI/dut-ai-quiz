from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
ROOT_ENV_PATH = ROOT_DIR / ".env"


class CoreBaseSettings(BaseSettings):
    """Base settings loading environment variables from repository root `.env`."""

    model_config = SettingsConfigDict(
        env_file=(ROOT_ENV_PATH,),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )
