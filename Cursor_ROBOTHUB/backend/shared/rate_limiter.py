"""
Rate Limiting Utilities
"""
import time
import redis.asyncio as redis
from typing import Optional
import os

redis_client: Optional[redis.Redis] = None


async def init_redis():
    """Initialize Redis client"""
    global redis_client
    redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
    redis_client = redis.from_url(redis_url, decode_responses=True)


async def check_rate_limit(
    key: str,
    max_requests: int = 100,
    window_seconds: int = 60,
    sliding_window: bool = False
) -> tuple[bool, int]:
    """
    Check rate limit for a key
    
    Returns:
        (allowed, remaining)
    """
    if not redis_client:
        await init_redis()
    
    current_time = int(time.time())
    window_start = current_time - window_seconds
    
    # Use sorted set to track requests
    pipe = redis_client.pipeline()
    
    # Remove old entries
    pipe.zremrangebyscore(key, 0, window_start)
    
    # Count current requests
    pipe.zcard(key)
    
    # Add current request
    pipe.zadd(key, {str(current_time): current_time})
    
    # Set expiration
    pipe.expire(key, window_seconds)
    
    results = await pipe.execute()
    current_count = results[1]
    
    if current_count >= max_requests:
        return False, 0
    
    remaining = max_requests - current_count - 1
    return True, remaining


async def get_rate_limit_info(key: str, window_seconds: int = 60) -> dict:
    """Get rate limit information"""
    if not redis_client:
        await init_redis()
    
    current_time = int(time.time())
    window_start = current_time - window_seconds
    
    # Remove old entries and count
    await redis_client.zremrangebyscore(key, 0, window_start)
    count = await redis_client.zcard(key)
    
    return {
        'count': count,
        'window_seconds': window_seconds,
        'reset_at': current_time + window_seconds
    }

