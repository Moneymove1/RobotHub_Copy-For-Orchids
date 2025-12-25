"""
API Key Model
"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid
import hashlib

from app.core.database import Base


class ApiKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    name = Column(String(100), nullable=False)
    key_hash = Column(String(64), nullable=False, unique=True, index=True)
    key_prefix = Column(String(10), nullable=False)  # First 8 chars for display
    
    last_used_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, key_id: str) -> Optional["ApiKey"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(key_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["ApiKey"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.created_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_by_key(cls, db: AsyncSession, key: str) -> Optional["ApiKey"]:
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        result = await db.execute(
            select(cls).where(cls.key_hash == key_hash)
        )
        return result.scalar_one_or_none()

