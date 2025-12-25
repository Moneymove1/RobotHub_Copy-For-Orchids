"""
Shared Redis Client
"""
import os
import redis.asyncio as redis
import json
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    """Redis client wrapper with convenience methods"""
    
    def __init__(self):
        self.client = None
    
    async def initialize(self, redis_url: str = None):
        """Initialize Redis connection"""
        redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379')
        self.client = redis.from_url(redis_url, decode_responses=True)
        
        # Test connection
        await self.client.ping()
        logger.info("Redis client initialized")
    
    async def close(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()
            logger.info("Redis connection closed")
    
    async def get(self, key: str) -> str:
        """Get value from Redis"""
        return await self.client.get(key)
    
    async def set(self, key: str, value: str, ttl: int = None):
        """Set value in Redis with optional TTL"""
        if ttl:
            await self.client.setex(key, ttl, value)
        else:
            await self.client.set(key, value)
    
    async def delete(self, key: str):
        """Delete key from Redis"""
        await self.client.delete(key)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        return bool(await self.client.exists(key))
    
    async def publish(self, channel: str, message: dict):
        """Publish message to Redis channel"""
        await self.client.publish(channel, json.dumps(message))
    
    async def set_json(self, key: str, value: dict, ttl: int = None):
        """Set JSON value in Redis"""
        await self.set(key, json.dumps(value), ttl)
    
    async def get_json(self, key: str) -> dict:
        """Get JSON value from Redis"""
        value = await self.get(key)
        return json.loads(value) if value else None

# Global Redis instance
redis_client = RedisClient()

