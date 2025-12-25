"""
Trading Signals Endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user, require_entitlement
from app.models.user import User
from app.models.signal import Signal

router = APIRouter()


# Schemas
class SignalResponse(BaseModel):
    id: str
    pair: str
    type: str  # buy/sell
    entry: float
    stopLoss: float
    takeProfit: List[float]
    status: str
    result: Optional[float]
    sentAt: datetime
    closedAt: Optional[datetime]


class SignalStats(BaseModel):
    totalSignals: int
    winRate: float
    avgProfit: float
    avgLoss: float


# Endpoints
@router.get("", response_model=List[SignalResponse])
async def get_signals(
    limit: int = Query(default=50, le=100),
    status: Optional[str] = None,
    pair: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("signals"))
):
    """Get trading signals"""
    signals = await Signal.get_recent(
        db,
        limit=limit,
        status=status,
        pair=pair
    )
    
    return [
        SignalResponse(
            id=str(s.id),
            pair=s.pair,
            type=s.signal_type,
            entry=s.entry_price,
            stopLoss=s.stop_loss,
            takeProfit=s.take_profit,
            status=s.status,
            result=s.result_pips,
            sentAt=s.sent_at,
            closedAt=s.closed_at,
        )
        for s in signals
    ]


@router.get("/stats", response_model=SignalStats)
async def get_signal_stats(
    period: str = Query(default="30d"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("signals"))
):
    """Get signal statistics"""
    stats = await Signal.get_stats(db, period)
    
    return SignalStats(
        totalSignals=stats["total"],
        winRate=stats["win_rate"],
        avgProfit=stats["avg_profit"],
        avgLoss=stats["avg_loss"],
    )


@router.get("/{signal_id}", response_model=SignalResponse)
async def get_signal(
    signal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("signals"))
):
    """Get single signal"""
    signal = await Signal.get_by_id(db, signal_id)
    
    if not signal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Signal not found"
        )
    
    return SignalResponse(
        id=str(signal.id),
        pair=signal.pair,
        type=signal.signal_type,
        entry=signal.entry_price,
        stopLoss=signal.stop_loss,
        takeProfit=signal.take_profit,
        status=signal.status,
        result=signal.result_pips,
        sentAt=signal.sent_at,
        closedAt=signal.closed_at,
    )

