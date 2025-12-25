"""
Announcement Model
"""
from sqlalchemy import Column, String, DateTime, Integer, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List
import uuid

from app.core.database import Base


class Announcement(Base):
    __tablename__ = "announcements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    announcement_type = Column(String(50), default="info")  # info, warning, promotion
    priority = Column(Integer, default=0)
    
    active = Column(Boolean, default=True)
    expires_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_active(cls, db: AsyncSession) -> List["Announcement"]:
        now = datetime.utcnow()
        result = await db.execute(
            select(cls).where(
                cls.active == True,
                (cls.expires_at == None) | (cls.expires_at > now)
            ).order_by(cls.priority.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_all(cls, db: AsyncSession) -> List["Announcement"]:
        result = await db.execute(
            select(cls).order_by(cls.created_at.desc())
        )
        return result.scalars().all()

