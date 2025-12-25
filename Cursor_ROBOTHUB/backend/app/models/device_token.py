"""
Device Token Model
Stores FCM tokens for push notifications
"""
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
import enum

from app.models.user import Base


class DevicePlatform(str, enum.Enum):
    """Device platform types"""
    IOS = "ios"
    ANDROID = "android"
    WEB = "web"


class DeviceToken(Base):
    """Model for storing device FCM tokens"""
    __tablename__ = "device_tokens"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Token info
    token = Column(String(512), nullable=False, unique=True)
    platform = Column(Enum(DevicePlatform), nullable=False)
    device_name = Column(String(255), nullable=True)
    device_id = Column(String(255), nullable=True)  # Unique device identifier
    
    # Status
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="device_tokens")
    
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "platform": self.platform.value,
            "device_name": self.device_name,
            "is_active": self.is_active,
            "last_used": self.last_used.isoformat() if self.last_used else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

