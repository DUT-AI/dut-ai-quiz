from dishka import Provider, Scope, provide
from redis.asyncio import Redis, from_url

from core.config import redis_settings


def create_redis_client() -> Redis:
    """Create a configured async Redis client."""
    return from_url(
        redis_settings.redis_url,
        decode_responses=True,
    )


class RedisProvider(Provider):
    """Dishka provider for the shared Redis connection."""

    @provide(scope=Scope.APP)
    def get_redis(self) -> Redis:
        return create_redis_client()
