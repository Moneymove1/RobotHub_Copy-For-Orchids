"""
Email OTP Model
Stores one-time codes for email verification and password reset
"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class EmailOTP(Base):
    __tablename__ = "email_otps"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id'), nullable=True)
    
    # Email target
    email = Column(String(255), nullable=False)
    
    # Code (hashed)
    code_hash = Column(String(255), nullable=False)
    
    # Purpose
    purpose = Column(String(50), nullable=False)  # 'verification', 'password_reset', 'login'
    
    # Expiry
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Usage tracking
    consumed_at = Column(DateTime(timezone=True), nullable=True)
    attempts = Column(String(10), default="0")  # Number of failed attempts
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "purpose": self.purpose,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "consumed_at": self.consumed_at.isoformat() if self.consumed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
