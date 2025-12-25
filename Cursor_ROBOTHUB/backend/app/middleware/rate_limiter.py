"""
Rate Limiter Middleware
"""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import time

from app.core.config import settings
from app.core.redis import cache


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware using Redis"""
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/api/docs", "/api/redoc", "/api/openapi.json"]:
            return await call_next(request)
        
        # Get client identifier
        client_ip = request.client.host
        
        # Check if authenticated (use user ID for better limits)
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            client_id = f"user:{auth_header[7:20]}"  # Use part of token
        else:
            client_id = f"ip:{client_ip}"
        
        # Rate limit key
        key = f"ratelimit:{client_id}"
        window_key = f"ratelimit_window:{client_id}"
        
        # Check rate limit
        current_count = await cache.get(key) or 0
        
        if current_count >= settings.RATE_LIMIT_REQUESTS:
            return JSONResponse(
                status_code=429,
                content={
                    "error": True,
                    "message": "Too many requests. Please try again later.",
                    "retry_after": settings.RATE_LIMIT_WINDOW
                },
                headers={
                    "Retry-After": str(settings.RATE_LIMIT_WINDOW),
                    "X-RateLimit-Limit": str(settings.RATE_LIMIT_REQUESTS),
                    "X-RateLimit-Remaining": "0",
                }
            )
        
        # Increment counter
        new_count = await cache.increment(key)
        if new_count is None:
            new_count = 1  # Default when Redis is unavailable
        elif new_count == 1:
            await cache.expire(key, settings.RATE_LIMIT_WINDOW)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = max(0, settings.RATE_LIMIT_REQUESTS - (new_count or 0))
        response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_REQUESTS)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response

