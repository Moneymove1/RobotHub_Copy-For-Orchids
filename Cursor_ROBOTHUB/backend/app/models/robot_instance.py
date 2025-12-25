"""
Robot Instances Model
User-specific robot configurations and states
"""
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class RobotInstance(Base):
    __tablename__ = "robot_instances"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    robot_definition_id = Column(String(36), ForeignKey('robot_definitions.id'), nullable=False)
    mt5_account_id = Column(String(36), ForeignKey('mt5_accounts.id'), nullable=False)
    
    # User configuration (within allowed params)
    config = Column(JSON, nullable=False)
    
    # Config signature for integrity
    config_signature = Column(String(255), nullable=True)
    
    # Runtime status
    status = Column(String(50), default="stopped")  # stopped, running, error, paused
    
    # Last heartbeat from worker
    last_heartbeat = Column(DateTime(timezone=True), nullable=True)
    
    # Error tracking
    last_error = Column(String(500), nullable=True)
    error_count = Column(String(10), default="0")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "robot_definition_id": self.robot_definition_id,
            "mt5_account_id": self.mt5_account_id,
            "config": self.config,
            "status": self.status,
            "last_heartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None,
            "last_error": self.last_error,
            "error_count": int(self.error_count) if self.error_count else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
