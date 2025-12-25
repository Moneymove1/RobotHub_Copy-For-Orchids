"""
User Session Model
Tracks active sessions and refresh tokens
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from datetime import datetime
from typing import Optional
import uuid

from app.core.database import Base


class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    session_token = Column(String(255), nullable=False, unique=True, index=True)
    refresh_token = Column(String(255), unique=True)
    
    ip_address = Column(String(50)) # Using String instead of INET for simplicity with current setup
    user_agent = Column(Text)
    device_id = Column(String(64))
    
    is_2fa_verified = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    last_activity_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def create_session(
        cls, 
        db: AsyncSession, 
        user_id: uuid.UUID, 
        refresh_token: str,
        expires_at: datetime,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> "UserSession":
        session = cls(
            user_id=user_id,
            session_token=str(uuid.uuid4()),
            refresh_token=refresh_token,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)
        return session
    
    @classmethod
    async def get_by_refresh_token(cls, db: AsyncSession, token: str) -> Optional["UserSession"]:
        result = await db.execute(
            select(cls).where(cls.refresh_token == token)
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def revoke_refresh_token(cls, db: AsyncSession, token: str):
        await db.execute(
            delete(cls).where(cls.refresh_token == token)
        )
        await db.commit()
    
    @classmethod
    async def revoke_all_for_user(cls, db: AsyncSession, user_id: uuid.UUID):
        await db.execute(
            delete(cls).where(cls.user_id == user_id)
        )
        await db.commit()
