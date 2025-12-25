"""
Robot Log Model
"""
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid

from app.core.database import Base


class RobotLog(Base):
    __tablename__ = "robot_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    level = Column(String(20), nullable=False)  # info, warning, error, trade
    message = Column(Text, nullable=False)
    log_metadata = Column(JSON)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    @classmethod
    async def create(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        level: str,
        message: str,
        log_metadata: Optional[Dict[str, Any]] = None
    ) -> "RobotLog":
        log = cls(
            user_id=user_id,
            level=level,
            message=message,
            log_metadata=log_metadata,
        )
        db.add(log)
        await db.commit()
        await db.refresh(log)
        return log
    
    @classmethod
    async def get_by_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 50,
        level: Optional[str] = None
    ) -> List["RobotLog"]:
        query = select(cls).where(cls.user_id == user_id)
        
        if level:
            query = query.where(cls.level == level)
        
        query = query.order_by(cls.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

