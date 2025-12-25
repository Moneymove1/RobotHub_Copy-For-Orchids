"""
Robot Source File Model
Stores individual source code files for each robot definition
"""
from sqlalchemy import Column, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class RobotSourceFile(Base):
    __tablename__ = "robot_source_files"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    robot_definition_id = Column(String(36), ForeignKey('robot_definitions.id', ondelete='CASCADE'), nullable=False)
    
    # File metadata
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # 'python', 'mql5', 'json', 'binary'
    
    # Content (for text files)
    content = Column(Text, nullable=True)
    
    # For compiled binaries (stored in S3/R2)
    binary_url = Column(String(500), nullable=True)
    
    # Is this the main entry point file?
    is_entry_point = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "robot_definition_id": self.robot_definition_id,
            "filename": self.filename,
            "file_type": self.file_type,
            "content": self.content,
            "binary_url": self.binary_url,
            "is_entry_point": self.is_entry_point,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
