"""
Invoice Model
User invoices
"""
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from typing import List, Optional
import uuid

from app.core.database import Base


class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    invoice_number = Column(String(50), unique=True, nullable=False)
    
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    
    status = Column(String(50), nullable=False)  # pending, paid, failed, refunded
    
    stripe_invoice_id = Column(String(100))
    
    due_date = Column(DateTime)
    paid_at = Column(DateTime)
    
    pdf_url = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["Invoice"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.created_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def sum_amount(
        cls,
        db: AsyncSession,
        status: str = "paid",
        user_id: Optional[str] = None,
        after: Optional[datetime] = None
    ) -> float:
        query = select(func.sum(cls.amount)).where(cls.status == status)
        
        if user_id:
            query = query.where(cls.user_id == uuid.UUID(user_id))
        if after:
            query = query.where(cls.paid_at >= after)
        
        result = await db.execute(query)
        return result.scalar() or 0.0

