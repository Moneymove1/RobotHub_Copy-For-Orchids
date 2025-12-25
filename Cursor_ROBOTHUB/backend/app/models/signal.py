"""
Signal Model
Trading signals
"""
from sqlalchemy import Column, String, DateTime, Float, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import uuid

from app.core.database import Base


class Signal(Base):
    __tablename__ = "signals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    pair = Column(String(20), nullable=False, index=True)
    signal_type = Column(String(10), nullable=False)  # buy, sell
    
    entry_price = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=False)
    take_profit = Column(JSON, default=[])  # List of TP levels
    
    status = Column(String(20), default="active")  # active, closed, cancelled
    result_pips = Column(Float)
    
    analysis = Column(String(500))
    confidence = Column(Float)  # 0-100
    
    sent_at = Column(DateTime, default=datetime.utcnow, index=True)
    closed_at = Column(DateTime)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, signal_id: str) -> Optional["Signal"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(signal_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_recent(
        cls,
        db: AsyncSession,
        limit: int = 50,
        status: Optional[str] = None,
        pair: Optional[str] = None
    ) -> List["Signal"]:
        query = select(cls)
        
        if status:
            query = query.where(cls.status == status)
        if pair:
            query = query.where(cls.pair == pair)
        
        query = query.order_by(cls.sent_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def get_stats(cls, db: AsyncSession, period: str = "30d") -> Dict[str, Any]:
        # Parse period
        days = int(period.replace("d", ""))
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get closed signals in period
        result = await db.execute(
            select(cls).where(
                cls.status == "closed",
                cls.closed_at >= since
            )
        )
        signals = result.scalars().all()
        
        total = len(signals)
        wins = len([s for s in signals if s.result_pips and s.result_pips > 0])
        losses = len([s for s in signals if s.result_pips and s.result_pips < 0])
        
        avg_profit = 0
        avg_loss = 0
        if wins > 0:
            avg_profit = sum(s.result_pips for s in signals if s.result_pips and s.result_pips > 0) / wins
        if losses > 0:
            avg_loss = abs(sum(s.result_pips for s in signals if s.result_pips and s.result_pips < 0) / losses)
        
        return {
            "total": total,
            "win_rate": (wins / total * 100) if total > 0 else 0,
            "avg_profit": avg_profit,
            "avg_loss": avg_loss,
        }

