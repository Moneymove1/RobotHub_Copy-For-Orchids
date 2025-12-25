"""
Notification Model
"""
from sqlalchemy import Column, String, Boolean, DateTime, JSON, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    notification_type = Column(String(50), nullable=False)  # trade, signal, payment, system
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    data = Column(JSON)
    
    read = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, notification_id: str) -> Optional["Notification"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(notification_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 50,
        unread_only: bool = False
    ) -> List["Notification"]:
        query = select(cls).where(cls.user_id == user_id)
        
        if unread_only:
            query = query.where(cls.read == False)
        
        query = query.order_by(cls.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def get_unread_count(cls, db: AsyncSession, user_id: uuid.UUID) -> int:
        result = await db.execute(
            select(func.count(cls.id)).where(
                cls.user_id == user_id,
                cls.read == False
            )
        )
        return result.scalar() or 0
    
    @classmethod
    async def mark_as_read(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        notification_ids: List[str]
    ):
        await db.execute(
            update(cls).where(
                cls.user_id == user_id,
                cls.id.in_([uuid.UUID(nid) for nid in notification_ids])
            ).values(read=True)
        )
        await db.commit()
    
    @classmethod
    async def mark_all_as_read(cls, db: AsyncSession, user_id: uuid.UUID):
        await db.execute(
            update(cls).where(
                cls.user_id == user_id,
                cls.read == False
            ).values(read=True)
        )
        await db.commit()

