"""FastAPI dependencies for dependency injection."""
from typing import Annotated, AsyncGenerator
from fastapi import Depends
import redis.asyncio as aioredis
from loguru import logger

from app.config import Settings, get_settings
from app.client import OpenWeatherMapClient


# Redis connection pool (module level)
_redis_pool: aioredis.ConnectionPool | None = None


async def get_redis_client() -> AsyncGenerator[aioredis.Redis | None, None]:
    """Get Redis client for caching.

    Yields:
        Redis client or None if Redis is disabled
    """
    global _redis_pool

    settings = get_settings()

    if not settings.redis_enabled:
        yield None
        return

    try:
        if _redis_pool is None:
            _redis_pool = aioredis.ConnectionPool(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                password=settings.redis_password,
                decode_responses=True,
                max_connections=10,
            )

        redis_client = aioredis.Redis(connection_pool=_redis_pool)
        yield redis_client

    except Exception as e:
        logger.warning(f"Redis connection failed: {e}. Continuing without cache.")
        yield None


async def get_weather_client(
    settings: Annotated[Settings, Depends(get_settings)],
    redis_client: Annotated[aioredis.Redis | None, Depends(get_redis_client)],
) -> AsyncGenerator[OpenWeatherMapClient, None]:
    """Get OpenWeatherMap client with dependency injection.

    Args:
        settings: Application settings
        redis_client: Redis client for caching

    Yields:
        Configured OpenWeatherMap client
    """
    client = OpenWeatherMapClient(settings, redis_client)
    try:
        yield client
    finally:
        await client.close()
