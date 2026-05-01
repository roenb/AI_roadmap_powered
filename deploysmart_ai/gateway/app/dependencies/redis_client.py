import os
from redis.asyncio import Redis, ConnectionPool
from typing import Optional

# Configuration
# This environment variable should be set in your .env or deployment manifest
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6377/0")

# Global singletons for Connection Pool and Client Instance
_redis_pool: Optional[ConnectionPool] = None
_redis_client: Optional[Redis] = None


def get_redis_pool() -> ConnectionPool:
    """Initializes and returns the singleton Redis connection pool."""
    global _redis_pool
    if _redis_pool is None:
        # decode_responses=True is crucial for text data in Redis
        _redis_pool = ConnectionPool.from_url(REDIS_URL, decode_responses=True)
    return _redis_pool


def get_redis() -> Redis:
    """Returns the singleton Redis client instance (standard utility dependency)."""
    global _redis_client
    if _redis_client is None:
        # The Redis instance uses the connection pool singleton
        _redis_client = Redis(connection_pool=get_redis_pool())
    return _redis_client


def get_redis_client() -> Redis:
    """Returns the singleton Redis client instance (CRITICAL: Satisfies the failing import name)."""
    return get_redis()


async def close_redis_connection_pool():
    """Closes the Redis connection pool cleanly on application shutdown."""
    global _redis_pool
    if _redis_pool:
        # Disconnect all connections in the pool to ensure graceful exit
        await _redis_pool.disconnect()
        _redis_pool = None
        print("INFO: Redis connection pool closed.")