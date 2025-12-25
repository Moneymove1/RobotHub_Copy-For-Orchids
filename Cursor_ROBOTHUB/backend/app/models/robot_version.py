"""
Robot Version Model
Tracks version history for robot definitions with rollback capabilities
"""
from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class RobotVersion(Base):
    __tablename__ = "robot_versions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    robot_definition_id = Column(String(36), ForeignKey('robot_definitions.id'), nullable=False)
    
    # Version info
    version_number = Column(Integer, nullable=False)
    version_tag = Column(String(50), nullable=True)  # e.g., "v1.2.3" or "stable"
    
    # Snapshot of all files at this version
    snapshot = Column(JSONB, nullable=False)  # Full copy of files
    
    # Changelog
    changelog = Column(Text, nullable=True)
    
    # Creator
    created_by = Column(String(36), ForeignKey('users.id'), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "robot_definition_id": self.robot_definition_id,
            "version_number": self.version_number,
            "version_tag": self.version_tag,
            "snapshot": self.snapshot,
            "changelog": self.changelog,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
