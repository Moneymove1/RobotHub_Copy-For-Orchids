"""
Terminal Session Model
Guacamole sessions
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class TerminalSession(Base):
    __tablename__ = "terminal_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    trading_account_id = Column(UUID(as_uuid=True), ForeignKey("trading_accounts.id"), nullable=False)
    
    guacamole_connection_id = Column(String(100))
    guacamole_token = Column(Text)
    
    status = Column(String(50), default="active")  # active, revoked, expired
    
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, session_id: str) -> Optional["TerminalSession"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(session_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_active_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["TerminalSession"]:
        now = datetime.utcnow()
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.status == "active",
                cls.expires_at > now
            ).order_by(cls.created_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_active_for_account(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        trading_account_id: str
    ) -> Optional["TerminalSession"]:
        now = datetime.utcnow()
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.trading_account_id == uuid.UUID(trading_account_id),
                cls.status == "active",
                cls.expires_at > now
            ).limit(1)
        )
        return result.scalar_one_or_none()

