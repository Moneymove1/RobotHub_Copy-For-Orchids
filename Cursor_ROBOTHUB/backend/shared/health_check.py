"""
Advanced Health Check Utilities
Provides detailed health checks for services, databases, and external dependencies
"""
import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import redis.asyncio as redis
import aiohttp

logger = logging.getLogger(__name__)


class HealthChecker:
    """Comprehensive health check for services"""
    
    def __init__(self, db_session: AsyncSession = None, redis_client: redis.Redis = None):
        self.db_session = db_session
        self.redis_client = redis_client
    
    async def check_database(self) -> Dict[str, any]:
        """Check database connectivity and performance"""
        health = {
            'status': 'healthy',
            'latency_ms': 0,
            'error': None
        }
        
        if not self.db_session:
            health['status'] = 'unavailable'
            health['error'] = 'Database session not configured'
            return health
        
        try:
            start_time = datetime.utcnow()
            result = await self.db_session.execute(text("SELECT 1"))
            result.fetchone()
            
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            health['latency_ms'] = round(latency, 2)
            
            # Check connection pool
            # pool_size = self.db_session.bind.pool.size()
            # health['pool_size'] = pool_size
            
        except Exception as e:
            health['status'] = 'unhealthy'
            health['error'] = str(e)
            logger.error(f"Database health check failed: {e}")
        
        return health
    
    async def check_redis(self) -> Dict[str, any]:
        """Check Redis connectivity and performance"""
        health = {
            'status': 'healthy',
            'latency_ms': 0,
            'error': None
        }
        
        if not self.redis_client:
            health['status'] = 'unavailable'
            health['error'] = 'Redis client not configured'
            return health
        
        try:
            start_time = datetime.utcnow()
            await self.redis_client.ping()
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            health['latency_ms'] = round(latency, 2)
            
            # Check memory usage
            info = await self.redis_client.info('memory')
            health['memory_used_mb'] = round(int(info.get('used_memory', 0)) / 1024 / 1024, 2)
            health['memory_max_mb'] = round(int(info.get('maxmemory', 0)) / 1024 / 1024, 2) if info.get('maxmemory') else None
            
        except Exception as e:
            health['status'] = 'unhealthy'
            health['error'] = str(e)
            logger.error(f"Redis health check failed: {e}")
        
        return health
    
    async def check_external_service(self, name: str, url: str, timeout: int = 5) -> Dict[str, any]:
        """Check external service (Stripe, SendGrid, etc.)"""
        health = {
            'status': 'healthy',
            'latency_ms': 0,
            'error': None
        }
        
        try:
            start_time = datetime.utcnow()
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
                    latency = (datetime.utcnow() - start_time).total_seconds() * 1000
                    health['latency_ms'] = round(latency, 2)
                    
                    if response.status >= 400:
                        health['status'] = 'degraded'
                        health['error'] = f"HTTP {response.status}"
        except asyncio.TimeoutError:
            health['status'] = 'unhealthy'
            health['error'] = 'Timeout'
        except Exception as e:
            health['status'] = 'unhealthy'
            health['error'] = str(e)
            logger.error(f"External service {name} health check failed: {e}")
        
        return health
    
    async def get_comprehensive_health(self, check_external: bool = False) -> Dict[str, any]:
        """Get comprehensive health status for all components"""
        checks = {
            'timestamp': datetime.utcnow().isoformat(),
            'overall_status': 'healthy',
            'checks': {}
        }
        
        # Database check
        db_health = await self.check_database()
        checks['checks']['database'] = db_health
        if db_health['status'] != 'healthy':
            checks['overall_status'] = 'unhealthy'
        
        # Redis check
        redis_health = await self.check_redis()
        checks['checks']['redis'] = redis_health
        if redis_health['status'] != 'healthy' and checks['overall_status'] == 'healthy':
            checks['overall_status'] = 'degraded'
        
        # External services (optional)
        if check_external:
            # Stripe
            stripe_health = await self.check_external_service('stripe', 'https://api.stripe.com/v1/ping')
            checks['checks']['stripe'] = stripe_health
            
            # SendGrid (if needed)
            # sendgrid_health = await self.check_external_service('sendgrid', 'https://api.sendgrid.com/v3/user/profile')
            # checks['checks']['sendgrid'] = sendgrid_health
        
        return checks


async def create_health_check_endpoint(db_session: AsyncSession = None, redis_client: redis.Redis = None):
    """Create a health check endpoint handler"""
    health_checker = HealthChecker(db_session, redis_client)
    
    async def health_check(detailed: bool = False):
        """Health check endpoint handler"""
        if detailed:
            return await health_checker.get_comprehensive_health(check_external=True)
        else:
            health = await health_checker.get_comprehensive_health()
            return {
                'status': health['overall_status'],
                'timestamp': health['timestamp']
            }
    
    return health_check

