"""
Trading Account Model
MT5/MT4 Connected Accounts
"""
from sqlalchemy import Column, String, Boolean, DateTime, Float, Integer, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional, List
import uuid

from app.core.database import Base


class TradingAccount(Base):
    __tablename__ = "trading_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    broker = Column(String(100), nullable=False)
    login = Column(String(50), nullable=False)
    encrypted_password = Column(Text, nullable=False)
    server = Column(String(200), nullable=False)
    
    name = Column(String(200))
    account_type = Column(String(20), default="real")  # demo, real
    platform = Column(String(10), default="mt5")  # mt4, mt5
    
    metaapi_account_id = Column(String(100), unique=True, index=True)
    
    currency = Column(String(10), default="USD")
    leverage = Column(Integer, default=100)
    
    cached_balance = Column(Float, default=0.0)
    cached_equity = Column(Float, default=0.0)
    
    status = Column(String(50), default="pending")  # pending, connected, error, disconnected
    error_message = Column(Text)
    
    is_default = Column(Boolean, default=False)
    
    last_sync_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, account_id: str) -> Optional["TradingAccount"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(account_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["TradingAccount"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.is_default.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_by_login(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        login: str,
        server: str
    ) -> Optional["TradingAccount"]:
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.login == login,
                cls.server == server
            )
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_default(cls, db: AsyncSession, user_id: uuid.UUID) -> Optional["TradingAccount"]:
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.is_default == True
            )
        )
        return result.scalar_one_or_none()

