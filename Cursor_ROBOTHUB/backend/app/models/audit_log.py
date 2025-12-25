"""
Audit Log Model
"""
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), index=True)
    
    action = Column(String(100), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)  # auth, admin, security, user, robot
    
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    
    audit_metadata = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    @classmethod
    async def get_recent(
        cls,
        db: AsyncSession,
        category: Optional[str] = None,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100
    ) -> List["AuditLog"]:
        query = select(cls)
        
        if category:
            query = query.where(cls.category == category)
        if user_id:
            query = query.where(cls.user_id == uuid.UUID(user_id))
        if action:
            query = query.where(cls.action == action)
        
        query = query.order_by(cls.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

