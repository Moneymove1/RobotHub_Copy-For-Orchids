"""
Subscription Model
User subscriptions
"""
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class Subscription(Base):
    __tablename__ = "subscriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    
    stripe_subscription_id = Column(String(100), index=True)
    stripe_customer_id = Column(String(100))
    
    status = Column(String(50), nullable=False)  # active, cancelled, past_due, paused
    
    current_period_start = Column(DateTime, nullable=False)
    current_period_end = Column(DateTime, nullable=False)
    cancel_at_period_end = Column(Boolean, default=False)
    
    canceled_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    product = relationship("Product")
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, subscription_id: str) -> Optional["Subscription"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(subscription_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["Subscription"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.created_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def count(cls, db: AsyncSession, status: Optional[str] = None) -> int:
        query = select(func.count(cls.id))
        if status:
            query = query.where(cls.status == status)
        result = await db.execute(query)
        return result.scalar() or 0

