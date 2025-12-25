"""
Referral Models
Referral program
"""
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime
from typing import List, Dict, Any
import uuid

from app.core.database import Base


class Referral(Base):
    __tablename__ = "referrals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    referrer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    referred_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    status = Column(String(50), default="pending")  # pending, active, converted, expired
    
    commission_earned = Column(Float, default=0)
    first_purchase_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    referred_user = relationship("User", foreign_keys=[referred_user_id])
    
    @classmethod
    async def get_by_referrer(cls, db: AsyncSession, referrer_id: uuid.UUID) -> List["Referral"]:
        result = await db.execute(
            select(cls).where(cls.referrer_id == referrer_id).order_by(cls.created_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_stats(cls, db: AsyncSession, referrer_id: uuid.UUID) -> Dict[str, Any]:
        result = await db.execute(
            select(cls).where(cls.referrer_id == referrer_id)
        )
        referrals = result.scalars().all()
        
        total = len(referrals)
        active = len([r for r in referrals if r.status in ["active", "converted"]])
        total_earnings = sum(r.commission_earned for r in referrals)
        
        # Calculate pending earnings (not yet paid out)
        pending_earnings = total_earnings  # Simplified
        
        return {
            "total": total,
            "active": active,
            "pending_earnings": pending_earnings,
            "total_earnings": total_earnings,
        }


class ReferralPayout(Base):
    __tablename__ = "referral_payouts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    amount = Column(Float, nullable=False)
    method = Column(String(50), nullable=False)  # paypal, bank, crypto
    payment_details = Column(JSON)
    
    status = Column(String(50), default="pending")  # pending, approved, rejected, paid
    rejection_reason = Column(String(500))
    
    processed_at = Column(DateTime)
    processed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    requested_at = Column(DateTime, default=datetime.utcnow)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, payout_id: str):
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(payout_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> List["ReferralPayout"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id).order_by(cls.requested_at.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_by_status(cls, db: AsyncSession, status: str) -> List["ReferralPayout"]:
        result = await db.execute(
            select(cls).where(cls.status == status).order_by(cls.requested_at.asc())
        )
        return result.scalars().all()

