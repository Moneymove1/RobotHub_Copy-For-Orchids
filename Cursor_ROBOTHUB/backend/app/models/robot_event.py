"""
Robot Events Model
Audit trail for robot lifecycle events
"""
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Text
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class RobotEvent(Base):
    __tablename__ = "robot_events"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    robot_instance_id = Column(String(36), ForeignKey('robot_instances.id'), nullable=False)
    
    # Event type
    event_type = Column(String(50), nullable=False)  # START, STOP, ERROR, TRADE, UPDATE, CONFIG_CHANGE
    
    # Event payload
    payload = Column(JSON, nullable=True)
    
    # Additional details
    message = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "robot_instance_id": self.robot_instance_id,
            "event_type": self.event_type,
            "payload": self.payload,
            "message": self.message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
