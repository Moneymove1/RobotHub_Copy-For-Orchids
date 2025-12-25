"""
Redis Connection and Cache Management
"""
import redis.asyncio as redis
from typing import Optional, Any
import json
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

redis_client: Optional[redis.Redis] = None


async def init_redis():
    """Initialize Redis connection"""
    global redis_client
    try:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            password=settings.REDIS_PASSWORD,
            encoding="utf-8",
            decode_responses=True,
        )
        await redis_client.ping()
        logger.info("Redis connection established")
    except Exception as e:
        logger.error(f"Redis connection failed: {e}")
        redis_client = None


async def close_redis():
    """Close Redis connection"""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("Redis connection closed")


def get_redis() -> Optional[redis.Redis]:
    """Get Redis client instance"""
    return redis_client


class CacheService:
    """Cache operations service"""
    
    def __init__(self, prefix: str = "rth"):
        self.prefix = prefix
    
    def _key(self, key: str) -> str:
        return f"{self.prefix}:{key}"
    
    async def get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        if not redis_client:
            return None
        try:
            data = await redis_client.get(self._key(key))
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set cached value with TTL"""
        if not redis_client:
            return False
        try:
            await redis_client.setex(
                self._key(key),
                ttl,
                json.dumps(value)
            )
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete cached value"""
        if not redis_client:
            return False
        try:
            await redis_client.delete(self._key(key))
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        if not redis_client:
            return False
        try:
            return await redis_client.exists(self._key(key)) > 0
        except Exception:
            return False
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment counter"""
        if not redis_client:
            return None
        try:
            return await redis_client.incrby(self._key(key), amount)
        except Exception:
            return None
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration on key"""
        if not redis_client:
            return False
        try:
            return await redis_client.expire(self._key(key), ttl)
        except Exception:
            return False


cache = CacheService()

