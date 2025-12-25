"""
Entitlement Model
User access permissions
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime
from typing import Optional, List
import uuid

from app.core.database import Base


class Entitlement(Base):
    __tablename__ = "entitlements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    scope = Column(String(100), nullable=False, index=True)  # signals, robot, terminal, vip, indicator:*
    source = Column(String(200))  # purchase:sku, manual, promo
    
    active = Column(Boolean, default=True)
    expires_at = Column(DateTime, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_active_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["Entitlement"]:
        now = datetime.utcnow()
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.active == True,
                cls.expires_at > now
            )
        )
        return result.scalars().all()
    
    @classmethod
    async def has_active(cls, db: AsyncSession, user_id: uuid.UUID, scope: str) -> bool:
        now = datetime.utcnow()
        result = await db.execute(
            select(cls.id).where(
                cls.user_id == user_id,
                cls.scope == scope,
                cls.active == True,
                cls.expires_at > now
            ).limit(1)
        )
        return result.scalar_one_or_none() is not None
    
    @classmethod
    async def grant(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        scope: str,
        expires_at: datetime,
        source: Optional[str] = None
    ) -> "Entitlement":
        entitlement = cls(
            user_id=user_id,
            scope=scope,
            source=source,
            expires_at=expires_at,
        )
        db.add(entitlement)
        await db.commit()
        await db.refresh(entitlement)
        return entitlement
    
    @classmethod
    async def revoke(cls, db: AsyncSession, user_id: uuid.UUID, scope: str) -> int:
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.scope == scope,
                cls.active == True
            )
        )
        entitlements = result.scalars().all()
        
        count = 0
        for ent in entitlements:
            ent.active = False
            count += 1
        
        await db.commit()
        return count

