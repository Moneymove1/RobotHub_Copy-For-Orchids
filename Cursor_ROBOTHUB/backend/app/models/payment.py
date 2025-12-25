"""
Payment Model
"""
from sqlalchemy import Column, String, DateTime, Numeric, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional, List
import uuid

from app.core.database import Base


class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    stripe_payment_id = Column(String(255), unique=True, index=True)
    stripe_customer_id = Column(String(255), index=True)
    
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), default="USD")
    status = Column(String(50), nullable=False)  # succeeded, pending, failed, refunded
    
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=True)
    product_name = Column(String(255))
    
    description = Column(Text)
    receipt_url = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def create(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        amount: float,
        status: str,
        stripe_payment_id: Optional[str] = None,
        product_name: Optional[str] = None,
        **kwargs
    ) -> "Payment":
        payment = cls(
            user_id=user_id,
            amount=amount,
            status=status,
            stripe_payment_id=stripe_payment_id,
            product_name=product_name,
            **kwargs
        )
        db.add(payment)
        await db.commit()
        await db.refresh(payment)
        return payment
    
    @classmethod
    async def get_by_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 50
    ) -> List["Payment"]:
        query = select(cls).where(cls.user_id == user_id).order_by(cls.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def get_by_stripe_id(
        cls,
        db: AsyncSession,
        stripe_payment_id: str
    ) -> Optional["Payment"]:
        query = select(cls).where(cls.stripe_payment_id == stripe_payment_id)
        result = await db.execute(query)
        return result.scalars().first()

