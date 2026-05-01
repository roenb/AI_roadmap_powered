import os
from functools import lru_cache

import redis.asyncio as redis

from ..utils.logging import logger

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6377/0")

_redis_client: redis.Redis | None = None


def _get_redis_client() -> redis.Redis:
    """
    Lazily create a single shared async Redis client.
    """
    global _redis_client
    if _redis_client is None:
        logger.info(f"Connecting to Redis at {REDIS_URL}")
        _redis_client = redis.from_url(
            REDIS_URL, decode_responses=True
        )
    return _redis_client


async def get_redis() -> redis.Redis:
    """
    FastAPI dependency wrapper for the Redis client.
    """
    return _get_redis_client()
