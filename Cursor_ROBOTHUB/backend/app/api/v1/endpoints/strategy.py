"""
Strategy Engine API Endpoints
Server-side signal evaluation and robot control
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from app.core.database import get_db
from app.api.deps import get_current_user, require_admin
from app.models.user import User
from app.services.strategy_engine import (
    StrategyEngine,
    create_engine,
    get_engine,
    remove_engine,
    list_engines
)
from app.services.strategy_engine.state import RobotState
from app.services.strategy_engine.engine import MarketSnapshot, TradeDecision

logger = logging.getLogger(__name__)
router = APIRouter()


# ============== Request/Response Models ==============

class OHLCVData(BaseModel):
    """OHLCV candle data"""
    open: List[float] = Field(..., description="Open prices")
    high: List[float] = Field(..., description="High prices")
    low: List[float] = Field(..., description="Low prices")
    close: List[float] = Field(..., description="Close prices")
    volume: Optional[List[float]] = Field(None, description="Volume data")


class MarketSnapshotRequest(BaseModel):
    """Market snapshot from EA for evaluation"""
    symbol: str = Field(..., description="Trading symbol (e.g., EURUSD)")
    timeframe: str = Field(..., description="Timeframe (e.g., H1, M15)")
    ohlcv: OHLCVData = Field(..., description="OHLCV data")
    bid: float = Field(..., description="Current bid price")
    ask: float = Field(..., description="Current ask price")
    spread: float = Field(..., description="Current spread in pips")
    balance: float = Field(..., description="Account balance")
    equity: float = Field(..., description="Account equity")
    margin_free: float = Field(0.0, description="Free margin")
    open_trades: int = Field(0, description="Number of open trades")
    daily_trades: int = Field(0, description="Trades today")
    daily_pnl: float = Field(0.0, description="Today's P&L percentage")
    max_equity: float = Field(0.0, description="Max equity for drawdown")
    tick_value: float = Field(10.0, description="Value per pip per lot")
    point: float = Field(0.0001, description="Point value")
    digits: int = Field(5, description="Price digits")


class TradeDecisionResponse(BaseModel):
    """Trade decision response"""
    should_trade: bool
    direction: str
    symbol: str
    lot_size: float
    entry_price: float
    stop_loss: float
    take_profit: float
    confidence: float
    strategy_version: str
    reasons: List[str]
    warnings: List[str]
    timestamp: str


class RobotStateResponse(BaseModel):
    """Robot state information"""
    robot_id: str
    state: str
    state_since: str
    time_in_state_seconds: int
    is_trading_allowed: bool
    is_operational: bool
    metrics: Dict[str, Any]


class CreateEngineRequest(BaseModel):
    """Request to create a strategy engine"""
    robot_id: str = Field(..., description="Unique robot identifier")
    risk_per_trade: float = Field(1.0, description="Risk per trade percentage")
    max_daily_loss: float = Field(5.0, description="Max daily loss percentage")
    max_drawdown: float = Field(20.0, description="Max drawdown percentage")
    max_open_trades: int = Field(5, description="Max concurrent trades")


class ControlRobotRequest(BaseModel):
    """Request to control a robot"""
    action: str = Field(..., description="Action: start, pause, resume, stop, emergency_stop")
    reason: Optional[str] = Field(None, description="Reason for action")


# ============== Endpoints ==============

@router.post("/evaluate", response_model=TradeDecisionResponse)
async def evaluate_signal(
    snapshot: MarketSnapshotRequest,
    robot_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Evaluate market snapshot and get trade decision
    
    This is the main endpoint called by the EA to get trading signals.
    All strategy logic runs server-side for IP protection.
    """
    # Get or create engine for this robot
    engine = get_engine(robot_id)
    
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No engine found for robot {robot_id}"
        )
    
    # Create market snapshot from request
    market_snapshot = MarketSnapshot(
        symbol=snapshot.symbol,
        timeframe=snapshot.timeframe,
        open=snapshot.ohlcv.open,
        high=snapshot.ohlcv.high,
        low=snapshot.ohlcv.low,
        close=snapshot.ohlcv.close,
        volume=snapshot.ohlcv.volume or [],
        bid=snapshot.bid,
        ask=snapshot.ask,
        spread=snapshot.spread,
        balance=snapshot.balance,
        equity=snapshot.equity,
        margin_free=snapshot.margin_free,
        open_trades=snapshot.open_trades,
        daily_trades=snapshot.daily_trades,
        daily_pnl=snapshot.daily_pnl,
        max_equity=snapshot.max_equity,
        tick_value=snapshot.tick_value,
        point=snapshot.point,
        digits=snapshot.digits
    )
    
    # Evaluate and get decision
    decision = engine.evaluate(market_snapshot)
    
    logger.info(
        f"Evaluated signal for {robot_id}: {decision.direction} "
        f"(confidence: {decision.confidence}%)"
    )
    
    return TradeDecisionResponse(
        should_trade=decision.should_trade,
        direction=decision.direction,
        symbol=decision.symbol,
        lot_size=decision.lot_size,
        entry_price=decision.entry_price,
        stop_loss=decision.stop_loss,
        take_profit=decision.take_profit,
        confidence=decision.confidence,
        strategy_version=decision.strategy_version,
        reasons=decision.reasons,
        warnings=decision.warnings,
        timestamp=decision.timestamp.isoformat()
    )


@router.post("/engines", response_model=Dict[str, Any])
async def create_strategy_engine(
    request: CreateEngineRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new strategy engine for a robot"""
    # Check if engine already exists
    if get_engine(request.robot_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Engine already exists for robot {request.robot_id}"
        )
    
    # Import config classes
    from app.services.strategy_engine.risk import RiskConfig
    
    # Create risk config
    risk_config = RiskConfig(
        risk_per_trade_percent=request.risk_per_trade,
        max_daily_loss_percent=request.max_daily_loss,
        max_drawdown_percent=request.max_drawdown,
        max_open_trades=request.max_open_trades
    )
    
    # Create engine
    engine = create_engine(
        robot_id=request.robot_id,
        risk_config=risk_config
    )
    
    logger.info(f"Created strategy engine for robot {request.robot_id}")
    
    return {
        "message": "Engine created successfully",
        "robot_id": request.robot_id,
        "state": engine.get_state()
    }


@router.get("/engines", response_model=List[str])
async def list_strategy_engines(
    current_user: User = Depends(get_current_user)
):
    """List all registered strategy engines"""
    return list_engines()


@router.get("/engines/{robot_id}", response_model=RobotStateResponse)
async def get_engine_state(
    robot_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get strategy engine state for a robot"""
    engine = get_engine(robot_id)
    
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No engine found for robot {robot_id}"
        )
    
    state_info = engine.get_state()
    
    return RobotStateResponse(
        robot_id=state_info["robot_id"],
        state=state_info["state"],
        state_since=state_info["state_since"],
        time_in_state_seconds=state_info["time_in_state_seconds"],
        is_trading_allowed=state_info["is_trading_allowed"],
        is_operational=state_info["is_operational"],
        metrics=state_info["metrics"]
    )


@router.post("/engines/{robot_id}/control", response_model=Dict[str, Any])
async def control_robot(
    robot_id: str,
    request: ControlRobotRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Control a robot's state (start, pause, resume, stop, emergency_stop)"""
    engine = get_engine(robot_id)
    
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No engine found for robot {robot_id}"
        )
    
    action = request.action.lower()
    transition = None
    
    if action == "start":
        transition = engine.start()
    elif action == "pause":
        transition = engine.pause()
    elif action == "resume":
        transition = engine.resume()
    elif action == "stop":
        transition = engine.pause()  # Stop = Pause in our model
    elif action == "emergency_stop":
        transition = engine.emergency_stop(request.reason or "User requested emergency stop")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown action: {action}"
        )
    
    logger.info(f"Robot {robot_id} control action: {action}")
    
    return {
        "message": f"Action '{action}' executed",
        "robot_id": robot_id,
        "transition": transition.to_dict() if transition else None,
        "current_state": engine.get_state()
    }


@router.delete("/engines/{robot_id}")
async def delete_engine(
    robot_id: str,
    current_user: User = Depends(get_current_user)
):
    """Remove a strategy engine"""
    if not get_engine(robot_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No engine found for robot {robot_id}"
        )
    
    # Stop engine first
    engine = get_engine(robot_id)
    engine.pause()
    
    # Remove from registry
    remove_engine(robot_id)
    
    logger.info(f"Removed strategy engine for robot {robot_id}")
    
    return {"message": f"Engine {robot_id} removed successfully"}


# ============== Admin Endpoints ==============

@router.post("/admin/kill-switch")
async def global_kill_switch(
    reason: str = "Emergency",
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Emergency stop all robots (Admin only)
    
    This immediately stops all trading across all robots.
    """
    stopped_count = 0
    errors = []
    
    for robot_id in list_engines():
        try:
            engine = get_engine(robot_id)
            if engine:
                engine.emergency_stop(f"Global kill switch: {reason}")
                stopped_count += 1
        except Exception as e:
            errors.append(f"{robot_id}: {str(e)}")
    
    logger.warning(f"GLOBAL KILL SWITCH activated: {reason}")
    
    return {
        "message": "Global kill switch activated",
        "stopped_count": stopped_count,
        "errors": errors,
        "reason": reason,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/admin/engines")
async def admin_list_all_engines(
    current_user: User = Depends(require_admin)
):
    """Get detailed info on all engines (Admin only)"""
    engines_info = []
    
    for robot_id in list_engines():
        engine = get_engine(robot_id)
        if engine:
            engines_info.append(engine.get_state())
    
    return {
        "total_engines": len(engines_info),
        "engines": engines_info
    }


@router.post("/admin/reset/{robot_id}")
async def admin_reset_robot(
    robot_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Reset a halted robot (Admin only)"""
    engine = get_engine(robot_id)
    
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No engine found for robot {robot_id}"
        )
    
    # Reset from halted state
    transition = engine.state_manager.reset()
    
    if not transition:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Robot is not in HALTED state"
        )
    
    logger.info(f"Admin reset robot {robot_id}")
    
    return {
        "message": "Robot reset successfully",
        "robot_id": robot_id,
        "new_state": engine.get_state()
    }

