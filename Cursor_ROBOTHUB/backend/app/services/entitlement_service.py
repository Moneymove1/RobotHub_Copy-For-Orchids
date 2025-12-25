"""
Entitlement Service
Manage user access permissions
"""
import logging
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entitlement import Entitlement

logger = logging.getLogger(__name__)


class EntitlementService:
    """Service for managing user entitlements"""
    
    async def grant(
        self,
        db: AsyncSession,
        user_id: str,
        scope: str,
        source: Optional[str] = None,
        duration_days: int = 30
    ) -> Entitlement:
        """Grant entitlement to user"""
        import uuid
        
        expires_at = datetime.utcnow() + timedelta(days=duration_days)
        
        entitlement = Entitlement(
            user_id=uuid.UUID(user_id),
            scope=scope,
            source=source,
            expires_at=expires_at,
        )
        db.add(entitlement)
        await db.commit()
        await db.refresh(entitlement)
        
        logger.info(f"Granted {scope} to user {user_id} until {expires_at}")
        return entitlement
    
    async def revoke(
        self,
        db: AsyncSession,
        user_id: str,
        scope: str
    ) -> int:
        """Revoke entitlement from user"""
        import uuid
        
        count = await Entitlement.revoke(db, uuid.UUID(user_id), scope)
        logger.info(f"Revoked {count} {scope} entitlements from user {user_id}")
        return count
    
    async def has_access(
        self,
        db: AsyncSession,
        user_id: str,
        scope: str
    ) -> bool:
        """Check if user has access to scope"""
        import uuid
        
        # Check VIP first (includes all access)
        has_vip = await Entitlement.has_active(db, uuid.UUID(user_id), "vip")
        if has_vip:
            return True
        
        # Check specific scope
        return await Entitlement.has_active(db, uuid.UUID(user_id), scope)
    
    async def get_active_scopes(
        self,
        db: AsyncSession,
        user_id: str
    ) -> List[str]:
        """Get all active scopes for user"""
        import uuid
        
        entitlements = await Entitlement.get_active_by_user(db, uuid.UUID(user_id))
        return [e.scope for e in entitlements]
    
    async def extend(
        self,
        db: AsyncSession,
        user_id: str,
        scope: str,
        additional_days: int
    ) -> Optional[Entitlement]:
        """Extend existing entitlement"""
        import uuid
        
        entitlements = await Entitlement.get_active_by_user(db, uuid.UUID(user_id))
        
        for ent in entitlements:
            if ent.scope == scope:
                ent.expires_at += timedelta(days=additional_days)
                await db.commit()
                await db.refresh(ent)
                logger.info(f"Extended {scope} for user {user_id} by {additional_days} days")
                return ent
        
        return None
    
    async def get_expiring_soon(
        self,
        db: AsyncSession,
        days: int = 7
    ) -> List[Entitlement]:
        """Get entitlements expiring within days"""
        from sqlalchemy import select, and_
        
        now = datetime.utcnow()
        threshold = now + timedelta(days=days)
        
        result = await db.execute(
            select(Entitlement).where(
                and_(
                    Entitlement.active == True,
                    Entitlement.expires_at > now,
                    Entitlement.expires_at <= threshold
                )
            )
        )
        return result.scalars().all()


entitlement_service = EntitlementService()

