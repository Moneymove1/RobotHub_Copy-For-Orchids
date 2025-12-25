"""
Trades Endpoints
Trade history and management
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.trade import Trade
from app.services.metaapi_service import metaapi_service
from app.core.websocket import manager

router = APIRouter()


# Schemas
class TradeResponse(BaseModel):
    id: str
    pair: str
    type: str
    volume: float
    openPrice: float
    closePrice: Optional[float]
    stopLoss: Optional[float]
    takeProfit: Optional[float]
    profit: float
    commission: float
    swap: float
    status: str
    openedAt: datetime
    closedAt: Optional[datetime]
    magicNumber: Optional[int]


class TradeStats(BaseModel):
    totalTrades: int
    winRate: float
    totalProfit: float
    avgWin: float
    avgLoss: float
    profitFactor: float


class CloseTradeRequest(BaseModel):
    volume: Optional[float] = None  # Partial close


# Endpoints
@router.get("", response_model=List[TradeResponse])
async def get_trades(
    limit: int = Query(default=50, le=500),
    status: Optional[str] = None,  # open, closed
    pair: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trade history"""
    trades = await Trade.get_by_user(
        db,
        user_id=current_user.id,
        limit=limit,
        status=status,
        pair=pair
    )
    
    return [
        TradeResponse(
            id=str(t.id),
            pair=t.pair,
            type=t.trade_type,
            volume=t.volume,
            openPrice=t.open_price,
            closePrice=t.close_price,
            stopLoss=t.stop_loss,
            takeProfit=t.take_profit,
            profit=t.profit,
            commission=t.commission,
            swap=t.swap,
            status=t.status,
            openedAt=t.opened_at,
            closedAt=t.closed_at,
            magicNumber=t.magic_number,
        )
        for t in trades
    ]


@router.get("/stats", response_model=TradeStats)
async def get_trade_stats(
    period: str = Query(default="30d"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trading statistics"""
    stats = await Trade.get_stats(db, current_user.id, period)
    
    return TradeStats(
        totalTrades=stats["total"],
        winRate=stats["win_rate"],
        totalProfit=stats["total_profit"],
        avgWin=stats["avg_win"],
        avgLoss=stats["avg_loss"],
        profitFactor=stats["profit_factor"],
    )


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get single trade"""
    trade = await Trade.get_by_id(db, trade_id)
    
    if not trade or trade.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )
    
    return TradeResponse(
        id=str(trade.id),
        pair=trade.pair,
        type=trade.trade_type,
        volume=trade.volume,
        openPrice=trade.open_price,
        closePrice=trade.close_price,
        stopLoss=trade.stop_loss,
        takeProfit=trade.take_profit,
        profit=trade.profit,
        commission=trade.commission,
        swap=trade.swap,
        status=trade.status,
        openedAt=trade.opened_at,
        closedAt=trade.closed_at,
        magicNumber=trade.magic_number,
    )


@router.post("/{trade_id}/close")
async def close_trade(
    trade_id: str,
    request: CloseTradeRequest = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Close an open trade"""
    trade = await Trade.get_by_id(db, trade_id)
    
    if not trade or trade.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )
    
    if trade.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trade is not open"
        )
    
    # Close via MetaAPI
    try:
        result = await metaapi_service.close_position(
            trade.metaapi_position_id,
            volume=request.volume if request else None
        )
        
        # Update trade
        trade.status = "closed"
        trade.close_price = result.get("closePrice")
        trade.profit = result.get("profit", 0)
        trade.closed_at = datetime.utcnow()
        await db.commit()
        
        # Broadcast trade update
        await manager.send_personal_message(str(trade.user_id), {
            "type": "trade_closed",
            "payload": {
                "id": str(trade.id),
                "profit": trade.profit,
                "pair": trade.pair,
                "timestamp": datetime.utcnow().isoformat()
            }
        })
        
        return {"message": "Trade closed", "profit": trade.profit}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to close trade: {str(e)}"
        )

