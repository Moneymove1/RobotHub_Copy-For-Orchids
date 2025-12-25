"""
Shared Middleware
Authentication, authorization, and request handling middleware
"""
from fastapi import Depends, HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, Any, List
import jwt
import os
import logging
from datetime import datetime, timedelta
from functools import wraps

logger = logging.getLogger(__name__)

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))

security = HTTPBearer(auto_error=False)


class AuthError(Exception):
    """Authentication error"""
    def __init__(self, message: str, status_code: int = 401):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def create_access_token(
    user_id: str,
    email: str,
    role: str = "user",
    extra_claims: Dict[str, Any] = None
) -> str:
    """Create a new JWT access token"""
    now = datetime.utcnow()
    expires = now + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": expires,
    }
    
    if extra_claims:
        payload.update(extra_claims)
    
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    """Create a new JWT refresh token"""
    now = datetime.utcnow()
    expires = now + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    
    payload = {
        "sub": user_id,
        "type": "refresh",
        "iat": now,
        "exp": expires,
    }
    
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired")
    except jwt.InvalidTokenError as e:
        raise AuthError(f"Invalid token: {str(e)}")


def verify_token_type(payload: Dict[str, Any], expected_type: str):
    """Verify the token type matches expected"""
    token_type = payload.get("type")
    if token_type != expected_type:
        raise AuthError(f"Expected {expected_type} token, got {token_type}")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
    request: Request = None,
) -> Dict[str, Any]:
    """
    Get the current authenticated user from the JWT token.
    Use as a FastAPI dependency.
    """
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = credentials.credentials
    
    try:
        payload = decode_token(token)
        verify_token_type(payload, "access")
        
        user = {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "role": payload.get("role", "user"),
        }
        
        # Optionally store user in request state
        if request:
            request.state.user = user
        
        return user
        
    except AuthError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Auth error: {str(e)}")
        raise HTTPException(status_code=401, detail="Could not validate credentials")


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> Optional[Dict[str, Any]]:
    """
    Get the current user if authenticated, or None if not.
    Useful for endpoints that work for both auth and anon users.
    """
    if not credentials:
        return None
    
    try:
        payload = decode_token(credentials.credentials)
        verify_token_type(payload, "access")
        
        return {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "role": payload.get("role", "user"),
        }
    except Exception:
        return None


async def require_admin(
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Require the user to be an admin.
    Use as a FastAPI dependency.
    """
    role = current_user.get("role", "")
    
    if role not in ("admin", "super_admin"):
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    
    return current_user


async def require_super_admin(
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Require the user to be a super admin.
    """
    role = current_user.get("role", "")
    
    if role != "super_admin":
        raise HTTPException(
            status_code=403,
            detail="Super admin access required"
        )
    
    return current_user


def require_roles(allowed_roles: List[str]):
    """
    Create a dependency that requires specific roles.
    Usage: Depends(require_roles(["admin", "moderator"]))
    """
    async def role_checker(
        current_user: Dict[str, Any] = Depends(get_current_user),
    ) -> Dict[str, Any]:
        role = current_user.get("role", "")
        
        if role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Required roles: {allowed_roles}"
            )
        
        return current_user
    
    return role_checker


class RateLimiter:
    """
    Simple in-memory rate limiter.
    For production, use Redis-based rate limiting.
    """
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests: Dict[str, List[datetime]] = {}
    
    def _clean_old_requests(self, key: str):
        """Remove requests older than 1 minute"""
        now = datetime.utcnow()
        cutoff = now - timedelta(minutes=1)
        self.requests[key] = [
            req for req in self.requests.get(key, [])
            if req > cutoff
        ]
    
    def is_allowed(self, key: str) -> bool:
        """Check if a request is allowed"""
        self._clean_old_requests(key)
        
        current_requests = len(self.requests.get(key, []))
        if current_requests >= self.requests_per_minute:
            return False
        
        if key not in self.requests:
            self.requests[key] = []
        self.requests[key].append(datetime.utcnow())
        
        return True
    
    async def __call__(self, request: Request):
        """FastAPI dependency for rate limiting"""
        # Use IP address as the rate limit key
        client_ip = request.client.host if request.client else "unknown"
        
        if not self.is_allowed(client_ip):
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again later."
            )


# Pre-configured rate limiters
default_rate_limiter = RateLimiter(requests_per_minute=60)
strict_rate_limiter = RateLimiter(requests_per_minute=10)
auth_rate_limiter = RateLimiter(requests_per_minute=5)


def get_client_ip(request: Request) -> str:
    """Get the client's real IP address"""
    # Check for forwarded header (behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    
    return request.client.host if request.client else "unknown"


async def log_request(request: Request):
    """Log incoming request details"""
    logger.info(
        f"{request.method} {request.url.path} "
        f"from {get_client_ip(request)}"
    )
