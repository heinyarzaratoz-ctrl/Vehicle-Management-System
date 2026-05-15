from functools import lru_cache

from redis import Redis
from redis.asyncio import Redis as AsyncRedis

from app.core.config import settings


@lru_cache
def get_redis_client() -> Redis:
    """Returns the shared Redis client for cache, websocket, and worker coordination."""
    return Redis.from_url(settings.redis_url, decode_responses=True)


def get_async_redis_client() -> AsyncRedis:
    return AsyncRedis.from_url(settings.redis_url, decode_responses=True)
