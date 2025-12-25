"""
Cache Decorator
Provides Redis-based caching decorator for functions
"""
import functools
import json
import hashlib
import logging
from typing import Callable, Any, Optional
import redis.asyncio as redis

logger = logging.getLogger(__name__)


def cache_result(
    ttl: int = 300,
    key_prefix: str = "cache",
    redis_client: Optional[redis.Redis] = None
):
    """
    Decorator to cache function results in Redis
    
    Args:
        ttl: Time to live in seconds (default: 5 minutes)
        key_prefix: Prefix for cache keys
        redis_client: Optional Redis client
    
    Usage:
        @cache_result(ttl=600, key_prefix="user_profile")
        async def get_user_profile(user_id: str):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            cache_key = _generate_cache_key(key_prefix, func.__name__, *args, **kwargs)
            
            # Try to get from cache
            if redis_client:
                try:
                    cached_value = await redis_client.get(cache_key)
                    if cached_value:
                        logger.debug(f"Cache hit: {cache_key}")
                        return json.loads(cached_value)
                except Exception as e:
                    logger.warning(f"Cache read error: {e}")
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            if redis_client:
                try:
                    await redis_client.setex(
                        cache_key,
                        ttl,
                        json.dumps(result, default=str)
                    )
                    logger.debug(f"Cached result: {cache_key} (TTL: {ttl}s)")
                except Exception as e:
                    logger.warning(f"Cache write error: {e}")
            
            return result
        
        # Add cache invalidation method
        async def invalidate_cache(*args, **kwargs):
            cache_key = _generate_cache_key(key_prefix, func.__name__, *args, **kwargs)
            if redis_client:
                try:
                    await redis_client.delete(cache_key)
                    logger.debug(f"Cache invalidated: {cache_key}")
                except Exception as e:
                    logger.warning(f"Cache invalidation error: {e}")
        
        wrapper.invalidate_cache = invalidate_cache
        return wrapper
    
    return decorator


def _generate_cache_key(prefix: str, func_name: str, *args, **kwargs) -> str:
    """Generate a cache key from function name and arguments"""
    # Create a hash of arguments
    key_data = json.dumps(
        {'args': args, 'kwargs': sorted(kwargs.items())},
        default=str,
        sort_keys=True
    )
    key_hash = hashlib.md5(key_data.encode()).hexdigest()[:12]
    
    return f"{prefix}:{func_name}:{key_hash}"


def invalidate_cache_pattern(pattern: str, redis_client: redis.Redis):
    """
    Invalidate all cache keys matching a pattern
    
    Args:
        pattern: Redis key pattern (e.g., "cache:user_profile:*")
        redis_client: Redis client instance
    """
    async def _invalidate():
        try:
            # Use SCAN to find matching keys (more efficient than KEYS)
            cursor = 0
            deleted_count = 0
            
            while True:
                cursor, keys = await redis_client.scan(cursor, match=pattern, count=100)
                if keys:
                    await redis_client.delete(*keys)
                    deleted_count += len(keys)
                
                if cursor == 0:
                    break
            
            logger.info(f"Invalidated {deleted_count} cache keys matching pattern: {pattern}")
            return deleted_count
        except Exception as e:
            logger.error(f"Cache pattern invalidation error: {e}")
            return 0
    
    return _invalidate()

