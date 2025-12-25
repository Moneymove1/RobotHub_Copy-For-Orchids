"""
Metrics Collection Utilities
"""
import time
from functools import wraps
from typing import Callable
import logging

logger = logging.getLogger(__name__)


def track_metrics(func_name: str = None):
    """
    Decorator to track function execution metrics
    
    Usage:
        @track_metrics("function_name")
        async def my_function():
            ...
    """
    def decorator(func: Callable):
        name = func_name or func.__name__
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                logger.info(f"Metric: {name} executed in {execution_time:.3f}s - SUCCESS")
                
                # Here you could send to metrics service (Prometheus, StatsD, etc.)
                # metrics.increment(f"{name}.success")
                # metrics.timing(f"{name}.duration", execution_time)
                
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                
                logger.error(f"Metric: {name} executed in {execution_time:.3f}s - ERROR: {e}")
                
                # metrics.increment(f"{name}.error")
                # metrics.timing(f"{name}.duration", execution_time)
                
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                logger.info(f"Metric: {name} executed in {execution_time:.3f}s - SUCCESS")
                
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                
                logger.error(f"Metric: {name} executed in {execution_time:.3f}s - ERROR: {e}")
                
                raise
        
        if hasattr(func, '__code__') and func.__code__.co_flags & 0x80:  # Check if async
            return async_wrapper
        return sync_wrapper
    
    return decorator


class MetricsCollector:
    """Simple metrics collector"""
    
    def __init__(self):
        self.counters = {}
        self.timings = {}
        self.gauges = {}
    
    def increment(self, metric_name: str, value: int = 1):
        """Increment counter"""
        self.counters[metric_name] = self.counters.get(metric_name, 0) + value
    
    def timing(self, metric_name: str, value: float):
        """Record timing"""
        if metric_name not in self.timings:
            self.timings[metric_name] = []
        self.timings[metric_name].append(value)
    
    def gauge(self, metric_name: str, value: float):
        """Set gauge value"""
        self.gauges[metric_name] = value
    
    def get_stats(self) -> dict:
        """Get all metrics"""
        timing_stats = {}
        for name, values in self.timings.items():
            if values:
                timing_stats[name] = {
                    'count': len(values),
                    'min': min(values),
                    'max': max(values),
                    'avg': sum(values) / len(values)
                }
        
        return {
            'counters': self.counters.copy(),
            'timings': timing_stats,
            'gauges': self.gauges.copy()
        }
    
    def reset(self):
        """Reset all metrics"""
        self.counters.clear()
        self.timings.clear()
        self.gauges.clear()


# Global metrics collector
metrics = MetricsCollector()

