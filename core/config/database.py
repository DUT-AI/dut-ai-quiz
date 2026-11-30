from pydantic import field_validator

from core.config._base import CoreBaseSettings


class DatabaseSettings(CoreBaseSettings):
    """PostgreSQL async database connection settings."""

    database_url: str = (
        "postgresql+asyncpg://dutai_dev:dutai_dev@127.0.0.1:6070/quizdb_dev"
    )

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        return value


db_settings = DatabaseSettings()
