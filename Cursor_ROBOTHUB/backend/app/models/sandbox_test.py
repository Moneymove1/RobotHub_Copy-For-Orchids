"""
Sandbox Test Model
Logs every test run in the Sandbox for audit and analysis
"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class SandboxTest(Base):
    __tablename__ = "sandbox_tests"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    robot_definition_id = Column(String(36), ForeignKey('robot_definitions.id'), nullable=False)
    robot_version_id = Column(String(36), ForeignKey('robot_versions.id'), nullable=True)
    
    # Test configuration
    test_type = Column(String(20), nullable=False)  # 'forward', 'backtest', 'paper'
    parameters = Column(JSONB, nullable=False)
    
    # Account used for testing
    account_id = Column(String(100), nullable=True)
    account_server = Column(String(100), nullable=True)
    
    # Status
    status = Column(String(20), default='pending')  # 'pending', 'running', 'completed', 'failed', 'cancelled'
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    
    # Results
    result_summary = Column(JSONB, nullable=True)  # {trades: 15, profit: 234.50, winRate: 0.73, maxDrawdown: -3.2}
    log_file_url = Column(String(500), nullable=True)
    
    # Creator
    created_by = Column(String(36), ForeignKey('users.id'), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self):
        return {
            "id": self.id,
            "robot_definition_id": self.robot_definition_id,
            "robot_version_id": self.robot_version_id,
            "test_type": self.test_type,
            "parameters": self.parameters,
            "account_id": self.account_id,
            "account_server": self.account_server,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "result_summary": self.result_summary,
            "log_file_url": self.log_file_url,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
