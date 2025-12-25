"""
Authentication Middleware for FastAPI
"""
import jwt
import os
from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db_session: AsyncSession = None
) -> dict:
    """Get current authenticated user from JWT token"""
    token = credentials.credentials
    jwt_secret = os.getenv('JWT_SECRET', 'your-secret-key-change-in-production')
    
    try:
        # Decode token
        payload = jwt.decode(token, jwt_secret, algorithms=['HS256'])
        user_id = payload.get('user_id')
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
        # Verify user exists and is active
        if db_session:
            query = text("""
                SELECT id, email, status, email_verified
                FROM users
                WHERE id = :user_id AND status = 'active' AND deleted_at IS NULL
            """)
            result = await db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found or inactive"
                )
            
            return {
                'id': str(user.id),
                'email': user.email,
                'status': user.status,
                'email_verified': user.email_verified
            }
        
        # If no db_session, just return user_id from token
        return {
            'id': user_id,
            'email': payload.get('email'),
            'status': 'active'
        }
        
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


async def require_admin(
    current_user: dict = Depends(get_current_user),
    db_session: AsyncSession = None
) -> dict:
    """Require admin role"""
    user_id = current_user['id']
    
    if db_session:
        query = text("""
            SELECT role FROM user_roles
            WHERE user_id = :user_id AND role = 'admin'
        """)
        result = await db_session.execute(query, {'user_id': user_id})
        admin_role = result.fetchone()
        
        if not admin_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
    
    return current_user

