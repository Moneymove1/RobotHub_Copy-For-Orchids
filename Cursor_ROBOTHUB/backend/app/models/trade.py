"""
Trade Model
User trades
"""
from sqlalchemy import Column, String, DateTime, Float, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import uuid

from app.core.database import Base


class Trade(Base):
    __tablename__ = "trades"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    trading_account_id = Column(UUID(as_uuid=True), ForeignKey("trading_accounts.id"))
    
    pair = Column(String(20), nullable=False, index=True)
    trade_type = Column(String(10), nullable=False)  # buy, sell
    
    volume = Column(Float, nullable=False)
    open_price = Column(Float, nullable=False)
    close_price = Column(Float)
    
    stop_loss = Column(Float)
    take_profit = Column(Float)
    
    profit = Column(Float, default=0)
    commission = Column(Float, default=0)
    swap = Column(Float, default=0)
    
    status = Column(String(20), default="open")  # open, closed
    magic_number = Column(Integer)
    
    metaapi_position_id = Column(String(100))
    
    opened_at = Column(DateTime, default=datetime.utcnow, index=True)
    closed_at = Column(DateTime)
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, trade_id: str) -> Optional["Trade"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(trade_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 50,
        status: Optional[str] = None,
        pair: Optional[str] = None
    ) -> List["Trade"]:
        query = select(cls).where(cls.user_id == user_id)
        
        if status:
            query = query.where(cls.status == status)
        if pair:
            query = query.where(cls.pair == pair)
        
        query = query.order_by(cls.opened_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def get_stats(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        period: str = "30d"
    ) -> Dict[str, Any]:
        # Parse period
        days = int(period.replace("d", ""))
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get closed trades in period
        result = await db.execute(
            select(cls).where(
                cls.user_id == user_id,
                cls.status == "closed",
                cls.closed_at >= since
            )
        )
        trades = result.scalars().all()
        
        total = len(trades)
        wins = len([t for t in trades if t.profit > 0])
        losses = len([t for t in trades if t.profit < 0])
        
        total_profit = sum(t.profit for t in trades)
        
        avg_win = 0
        avg_loss = 0
        if wins > 0:
            avg_win = sum(t.profit for t in trades if t.profit > 0) / wins
        if losses > 0:
            avg_loss = abs(sum(t.profit for t in trades if t.profit < 0) / losses)
        
        profit_factor = avg_win / avg_loss if avg_loss > 0 else 0
        
        return {
            "total": total,
            "win_rate": (wins / total * 100) if total > 0 else 0,
            "total_profit": total_profit,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_factor": profit_factor,
        }

