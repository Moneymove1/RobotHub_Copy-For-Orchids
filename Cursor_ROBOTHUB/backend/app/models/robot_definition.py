"""
Robot Definitions Model
Stores admin-defined robot strategies with versioning
"""
from sqlalchemy import Column, String, DateTime, Text, JSON, UniqueConstraint
from sqlalchemy.sql import func
from app.core.database import Base
import uuid



class RobotDefinition(Base):
    __tablename__ = "robot_definitions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)
    
    # Parameter constraints
    allowed_params = Column(JSON, nullable=False)  # {"risk_per_trade": {"min": 0.25, "max": 2.0}}
    locked_params = Column(JSON, nullable=False)   # ["entry_logic", "exit_logic"]
    default_config = Column(JSON, nullable=False)  # Default safe configuration
    
    # Strategy implementation (encrypted or reference)
    strategy_code_ref = Column(Text, nullable=True)
    
    # Metadata
    description = Column(Text)
    is_active = Column(String(10), default="true")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    __table_args__ = (
        UniqueConstraint('name', 'version', name='uq_robot_name_version'),
    )
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "allowed_params": self.allowed_params,
            "locked_params": self.locked_params,
            "default_config": self.default_config,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
