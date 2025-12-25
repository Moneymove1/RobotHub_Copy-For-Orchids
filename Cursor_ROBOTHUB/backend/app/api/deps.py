"""
API Dependencies
Authentication and authorization dependencies
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.core.security import decode_token, verify_api_key
from app.models.user import User
from app.models.api_key import ApiKey
from app.models.entitlement import Entitlement

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    token = credentials.credentials
    
    # Try JWT token first
    payload = decode_token(token)
    if payload:
        user_id = payload.get("sub")
        if user_id:
            user = await User.get_by_id(db, user_id)
            if user and user.status == "active":
                return user
    
    # Try API key
    api_key = await ApiKey.get_by_key(db, token)
    if api_key:
        user = await User.get_by_id(db, str(api_key.user_id))
        if user and user.status == "active":
            # Update last used
            api_key.last_used_at = datetime.utcnow()
            await db.commit()
            return user
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials"
    )


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user if authenticated, None otherwise"""
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


async def require_admin(
    current_user: User = Depends(get_current_user)
) -> None:
    """Require admin role"""
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )


def require_entitlement(scope: str):
    """Factory for entitlement requirement dependency"""
    async def check_entitlement(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> None:
        # Admins bypass entitlement checks
        if current_user.role in ["admin", "superadmin"]:
            return
        
        # Check VIP (includes all)
        has_vip = await Entitlement.has_active(db, current_user.id, "vip")
        if has_vip:
            return
        
        # Check specific scope
        has_scope = await Entitlement.has_active(db, current_user.id, scope)
        if not has_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access to '{scope}' requires a subscription"
            )
    
    return check_entitlement


from datetime import datetime

