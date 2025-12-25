"""
Product Model
"""
from sqlalchemy import Column, String, Boolean, DateTime, Float, JSON, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional, List
import uuid

from app.core.database import Base


class Product(Base):
    __tablename__ = "products"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    sku = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    
    product_type = Column(String(50), nullable=False)  # one_time, subscription
    billing_interval = Column(String(20))  # monthly, yearly (for subscriptions)
    
    features = Column(JSON, default=[])  # List of feature strings
    scopes = Column(JSON, default=[])  # List of entitlement scopes
    
    stripe_price_id = Column(String(100))
    stripe_product_id = Column(String(100))
    
    popular = Column(Boolean, default=False)
    active = Column(Boolean, default=True)
    sort_order = Column(Float, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, product_id: str) -> Optional["Product"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(product_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_sku(cls, db: AsyncSession, sku: str) -> Optional["Product"]:
        result = await db.execute(
            select(cls).where(cls.sku == sku)
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_active(cls, db: AsyncSession) -> List["Product"]:
        result = await db.execute(
            select(cls).where(cls.active == True).order_by(cls.sort_order)
        )
        return result.scalars().all()
    
    @classmethod
    async def get_all(cls, db: AsyncSession) -> List["Product"]:
        result = await db.execute(
            select(cls).order_by(cls.sort_order)
        )
        return result.scalars().all()

