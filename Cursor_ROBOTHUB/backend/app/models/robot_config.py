"""
Robot Configuration Model
"""
from sqlalchemy import Column, String, Boolean, DateTime, Float, Integer, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

from app.core.database import Base


class RobotConfig(Base):
    __tablename__ = "robot_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True, index=True)
    trading_account_id = Column(UUID(as_uuid=True), ForeignKey("trading_accounts.id"))
    
    enabled = Column(Boolean, default=False)
    
    # Risk settings
    risk_per_trade = Column(Float, default=2.0)
    max_daily_trades = Column(Integer, default=10)
    max_drawdown = Column(Float, default=10.0)
    
    # Trading pairs
    pairs = Column(JSON, default=["EURUSD"])
    
    # Indicators configuration
    indicators = Column(JSON, default={})
    
    # Trading hours
    trading_hours = Column(JSON, default={"start": "00:00", "end": "23:59"})
    
    # Features
    news_filter = Column(Boolean, default=True)
    trailing_stop = Column(Boolean, default=True)
    trailing_stop_distance = Column(Float, default=20.0)
    
    # Status
    status = Column(String(50), default="stopped")  # running, stopped, error
    error_message = Column(String(500))
    
    # Configuration hash for integrity
    config_hash = Column(String(64))
    config_hmac = Column(String(64))
    
    last_started_at = Column(DateTime)
    last_stopped_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    async def get_by_user(cls, db: AsyncSession, user_id: uuid.UUID) -> Optional["RobotConfig"]:
        result = await db.execute(
            select(cls).where(cls.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "riskPerTrade": self.risk_per_trade,
            "maxDailyTrades": self.max_daily_trades,
            "maxDrawdown": self.max_drawdown,
            "pairs": self.pairs,
            "indicators": self.indicators,
            "tradingHours": self.trading_hours,
            "newsFilter": self.news_filter,
            "trailingStop": self.trailing_stop,
            "trailingStopDistance": self.trailing_stop_distance,
        }

