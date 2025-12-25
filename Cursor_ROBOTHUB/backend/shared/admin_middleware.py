"""
Admin Authorization Middleware
Ensures only admin users can access admin endpoints
"""
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import os
from typing import Optional

security = HTTPBearer()

async def verify_admin_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Verify JWT token and check if user has admin role
    Returns user payload if admin, raises exception otherwise
    """
    try:
        token = credentials.credentials
        secret_key = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
        
        # Decode JWT token
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
        
        # Check if user has admin role/status
        # Adjust based on your token structure
        user_status = payload.get("status") or payload.get("role") or payload.get("user_status")
        
        if user_status != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication error: {str(e)}"
        )

