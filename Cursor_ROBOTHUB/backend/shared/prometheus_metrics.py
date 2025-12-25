"""
Prometheus Metrics Collection
Provides metrics for monitoring service performance
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client.core import CollectorRegistry
import time
from functools import wraps
from typing import Callable
import logging

logger = logging.getLogger(__name__)

# Create a custom registry
registry = CollectorRegistry()

# HTTP Metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status'],
    registry=registry
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    registry=registry
)

# Database Metrics
db_connections_active = Gauge(
    'db_connections_active',
    'Active database connections',
    registry=registry
)

db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['query_type'],
    registry=registry
)

# Redis Metrics
redis_commands_total = Counter(
    'redis_commands_total',
    'Total Redis commands',
    ['command'],
    registry=registry
)

redis_command_duration_seconds = Histogram(
    'redis_command_duration_seconds',
    'Redis command duration in seconds',
    ['command'],
    registry=registry
)

cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['cache_type'],
    registry=registry
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['cache_type'],
    registry=registry
)

# Business Metrics
active_users = Gauge(
    'active_users',
    'Number of active users',
    registry=registry
)

active_robots = Gauge(
    'active_robots',
    'Number of active trading robots',
    registry=registry
)

total_trades = Counter(
    'total_trades',
    'Total number of trades',
    ['status', 'type'],
    registry=registry
)

total_signals = Counter(
    'total_signals',
    'Total number of signals generated',
    ['signal_type'],
    registry=registry
)

# WebSocket Metrics
websocket_connections_active = Gauge(
    'websocket_connections_active',
    'Active WebSocket connections',
    registry=registry
)

websocket_messages_total = Counter(
    'websocket_messages_total',
    'Total WebSocket messages',
    ['message_type'],
    registry=registry
)

# Error Metrics
errors_total = Counter(
    'errors_total',
    'Total errors',
    ['error_type', 'service'],
    registry=registry
)


def track_request_duration(method: str, endpoint: str):
    """Decorator to track request duration"""
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                status = 'success'
                return result
            except Exception as e:
                status = 'error'
                errors_total.labels(error_type=type(e).__name__, service=endpoint).inc()
                raise
            finally:
                duration = time.time() - start_time
                http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)
                http_requests_total.labels(method=method, endpoint=endpoint, status=status).inc()
        return wrapper
    return decorator


def track_db_query(query_type: str):
    """Context manager to track database query duration"""
    class QueryTracker:
        def __init__(self):
            self.start_time = None
        
        def __enter__(self):
            self.start_time = time.time()
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if self.start_time:
                duration = time.time() - self.start_time
                db_query_duration_seconds.labels(query_type=query_type).observe(duration)
            return False
    
    return QueryTracker()


def track_redis_command(command: str):
    """Context manager to track Redis command duration"""
    class RedisTracker:
        def __init__(self):
            self.start_time = None
        
        def __enter__(self):
            self.start_time = time.time()
            redis_commands_total.labels(command=command).inc()
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if self.start_time:
                duration = time.time() - self.start_time
                redis_command_duration_seconds.labels(command=command).observe(duration)
            return False
    
    return RedisTracker()


def get_metrics():
    """Get Prometheus metrics in text format"""
    return generate_latest(registry)


def get_metrics_content_type():
    """Get content type for Prometheus metrics"""
    return CONTENT_TYPE_LATEST

