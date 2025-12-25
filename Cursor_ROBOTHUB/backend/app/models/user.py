"""
User Model
"""
from sqlalchemy import Column, String, Boolean, DateTime, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from datetime import datetime
from typing import Optional, List
import uuid

from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(50))
    country = Column(String(100))
    avatar_url = Column(String(500))
    
    role = Column(String(50), default="member")  # member, admin, superadmin
    status = Column(String(50), default="active")  # active, suspended, banned
    
    email_verified = Column(Boolean, default=False)
    kyc_verified = Column(Boolean, default=False)
    
    is_2fa_enabled = Column(Boolean, default=False)
    totp_secret = Column(Text)  # Encrypted
    backup_codes = Column(JSON)  # Hashed backup codes
    
    referral_code = Column(String(20), unique=True, index=True)
    referred_by_id = Column(UUID(as_uuid=True))
    
    onboarding_completed = Column(Boolean, default=False)
    onboarding_step = Column(String(50), default="welcome")
    onboarding_token = Column(String(100), unique=True, index=True)
    onboarding_token_expires = Column(DateTime)
    
    last_login_at = Column(DateTime)
    last_login_ip = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, user_id: str) -> Optional["User"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(user_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_email(cls, db: AsyncSession, email: str) -> Optional["User"]:
        result = await db.execute(
            select(cls).where(cls.email == email.lower())
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_referral_code(cls, db: AsyncSession, code: str) -> Optional["User"]:
        result = await db.execute(
            select(cls).where(cls.referral_code == code.upper())
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_all(
        cls,
        db: AsyncSession,
        search: Optional[str] = None,
        status: Optional[str] = None,
        role: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List["User"]:
        query = select(cls)
        
        if search:
            search_filter = or_(
                cls.email.ilike(f"%{search}%"),
                cls.first_name.ilike(f"%{search}%"),
                cls.last_name.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        if status:
            query = query.where(cls.status == status)
        
        if role:
            query = query.where(cls.role == role)
        
        query = query.order_by(cls.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def count(
        cls,
        db: AsyncSession,
        status: Optional[str] = None,
        created_after: Optional[datetime] = None
    ) -> int:
        query = select(func.count(cls.id))
        
        if status:
            query = query.where(cls.status == status)
        
        if created_after:
            query = query.where(cls.created_at >= created_after)
        
        result = await db.execute(query)
        return result.scalar() or 0

