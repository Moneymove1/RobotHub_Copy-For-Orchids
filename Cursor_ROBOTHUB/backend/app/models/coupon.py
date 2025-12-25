"""
Coupon Model
"""
from sqlalchemy import Column, String, DateTime, Float, Integer, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class Coupon(Base):
    __tablename__ = "coupons"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(200))
    
    discount_type = Column(String(20), nullable=False)  # percentage, fixed
    discount_value = Column(Float, nullable=False)
    
    max_uses = Column(Integer)
    uses_count = Column(Integer, default=0)
    
    product_ids = Column(JSON, default=[])  # Empty = all products
    
    active = Column(Boolean, default=True)
    expires_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def is_valid(self) -> bool:
        """Check if coupon is valid"""
        if not self.active:
            return False
        if self.expires_at and self.expires_at < datetime.utcnow():
            return False
        if self.max_uses and self.uses_count >= self.max_uses:
            return False
        return True
    
    @classmethod
    async def get_by_code(cls, db: AsyncSession, code: str) -> Optional["Coupon"]:
        result = await db.execute(
            select(cls).where(cls.code == code.upper())
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_all(cls, db: AsyncSession) -> List["Coupon"]:
        result = await db.execute(
            select(cls).order_by(cls.created_at.desc())
        )
        return result.scalars().all()

