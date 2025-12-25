"""
Trading Service - Cached Methods
Additional caching methods for trading statistics
"""
import json
import logging
from typing import Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


async def get_cached_trade_statistics(
    redis_client,
    user_id: str,
    period_days: int,
    db_session,
    calculate_stats_func
) -> Dict:
    """
    Get trade statistics with caching
    
    Cache key: user_stats:{user_id}:{period_days}
    TTL: 60 seconds (1 minute)
    """
    if not redis_client:
        return await calculate_stats_func(user_id, period_days)
    
    cache_key = f"user_stats:{user_id}:{period_days}"
    
    try:
        # Try cache first
        cached = await redis_client.get(cache_key)
        if cached:
            logger.debug(f"Cache hit: {cache_key}")
            return json.loads(cached)
    except Exception as e:
        logger.warning(f"Cache read error: {e}")
    
    # Calculate statistics
    stats = await calculate_stats_func(user_id, period_days)
    
    # Cache for 1 minute
    try:
        await redis_client.setex(cache_key, 60, json.dumps(stats, default=str))
        logger.debug(f"Cached stats: {cache_key}")
    except Exception as e:
        logger.warning(f"Cache write error: {e}")
    
    return stats

