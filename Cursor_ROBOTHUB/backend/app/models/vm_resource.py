"""
VM Resource Model
Represents a Windows VM in the pool
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime
from typing import Optional
import uuid

from app.core.database import Base


class VmResource(Base):
    __tablename__ = "vm_resources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host = Column(String(255), nullable=False)
    port = Column(Integer, default=3389)
    username = Column(String(100), nullable=False)
    password_encrypted = Column(Text, nullable=False)
    platform_type = Column(String(20), nullable=False) # mt4, mt5, any
    status = Column(String(50), default="available") # available, allocated, maintenance
    
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("mt5_accounts.id"), nullable=True)
    
    allocated_at = Column(DateTime, nullable=True)
    last_health_check = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_available(cls, db: AsyncSession, platform: str) -> Optional["VmResource"]:
        result = await db.execute(
            select(cls).where(
                cls.status == "available",
                (cls.platform_type == platform) | (cls.platform_type == "any")
            ).limit(1)
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def allocate_to_user(
        cls, 
        db: AsyncSession, 
        vm_id: uuid.UUID, 
        user_id: uuid.UUID, 
        account_id: uuid.UUID
    ):
        await db.execute(
            update(cls)
            .where(cls.id == vm_id)
            .values(
                status="allocated",
                user_id=user_id,
                account_id=account_id,
                allocated_at=datetime.utcnow()
            )
        )
        await db.commit()
    
    @classmethod
    async def get_by_user_account(
        cls, 
        db: AsyncSession, 
        user_id: uuid.UUID, 
        account_id: uuid.UUID
    ) -> Optional["VmResource"]:
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.account_id == account_id,
                cls.status == "allocated"
            )
        )
        return result.scalar_one_or_none()
