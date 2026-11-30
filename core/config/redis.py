from core.config._base import CoreBaseSettings


class RedisSettings(CoreBaseSettings):
    """Redis connection and cache TTL settings."""

    redis_url: str = "redis://127.0.0.1:6379/0"
    auth_cache_ttl: int = 600


redis_settings = RedisSettings()
