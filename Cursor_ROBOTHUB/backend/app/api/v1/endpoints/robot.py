"""
Robot Control Endpoints
Start/Stop, Configuration, Monitoring
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

from app.core.database import get_db
from app.api.deps import get_current_user, require_entitlement
from app.models.user import User
from app.models.robot_config import RobotConfig
from app.models.robot_log import RobotLog
from app.services.robot_service import robot_service
from app.services.audit_service import audit_service

router = APIRouter()


# Schemas
class RobotConfigRequest(BaseModel):
    enabled: bool = True
    riskPerTrade: float = 2.0
    maxDailyTrades: int = 10
    maxDrawdown: float = 10.0
    pairs: List[str] = ["EUR/USD"]
    indicators: Dict[str, Any] = {}
    tradingHours: Dict[str, str] = {"start": "00:00", "end": "23:59"}
    newsFilter: bool = True
    trailingStop: bool = True
    trailingStopDistance: float = 20.0


class RobotConfigResponse(BaseModel):
    id: str
    userId: str
    enabled: bool
    riskPerTrade: float
    maxDailyTrades: int
    maxDrawdown: float
    pairs: List[str]
    indicators: Dict[str, Any]
    tradingHours: Dict[str, str]
    newsFilter: bool
    trailingStop: bool
    trailingStopDistance: float
    status: str
    lastStartedAt: Optional[datetime]
    lastStoppedAt: Optional[datetime]
    updatedAt: datetime


class RobotStatusResponse(BaseModel):
    status: str
    enabled: bool
    uptime: int
    todayTrades: int
    todayProfit: float
    openPositions: int
    lastActivity: Optional[datetime]


class RobotLogResponse(BaseModel):
    id: str
    level: str
    message: str
    metadata: Optional[Dict[str, Any]]
    createdAt: datetime


# Allowed indicators based on entitlements
INDICATOR_ENTITLEMENTS = {
    "ema": None,  # Free
    "rsi": None,  # Free
    "macd": "indicator:macd",
    "bollinger": "indicator:bb",
    "atr": "indicator:atr",
    "adx": "indicator:adx",
    "vwap": "indicator:vwap",
    "ichimoku": "indicator:ichimoku",
}


# Endpoints
@router.get("/config", response_model=RobotConfigResponse)
async def get_robot_config(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get robot configuration"""
    config = await RobotConfig.get_by_user(db, current_user.id)
    
    if not config:
        # Create default config
        config = RobotConfig(
            user_id=current_user.id,
            enabled=False,
            risk_per_trade=2.0,
            max_daily_trades=10,
            max_drawdown=10.0,
            pairs=["EUR/USD"],
            indicators={},
            trading_hours={"start": "00:00", "end": "23:59"},
            news_filter=True,
            trailing_stop=True,
            trailing_stop_distance=20.0,
            status="stopped",
        )
        db.add(config)
        await db.commit()
        await db.refresh(config)
    
    return RobotConfigResponse(
        id=str(config.id),
        userId=str(config.user_id),
        enabled=config.enabled,
        riskPerTrade=config.risk_per_trade,
        maxDailyTrades=config.max_daily_trades,
        maxDrawdown=config.max_drawdown,
        pairs=config.pairs,
        indicators=config.indicators,
        tradingHours=config.trading_hours,
        newsFilter=config.news_filter,
        trailingStop=config.trailing_stop,
        trailingStopDistance=config.trailing_stop_distance,
        status=config.status,
        lastStartedAt=config.last_started_at,
        lastStoppedAt=config.last_stopped_at,
        updatedAt=config.updated_at,
    )


@router.put("/config", response_model=RobotConfigResponse)
async def update_robot_config(
    request: RobotConfigRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("robot"))
):
    """Update robot configuration"""
    config = await RobotConfig.get_by_user(db, current_user.id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot config not found"
        )
    
    # Validate indicators against entitlements
    for indicator in request.indicators.keys():
        required_scope = INDICATOR_ENTITLEMENTS.get(indicator.lower())
        if required_scope:
            has_entitlement = await require_entitlement(required_scope)(current_user, db)
            if not has_entitlement:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Indicator '{indicator}' requires additional purchase"
                )
    
    # Update config
    config.enabled = request.enabled
    config.risk_per_trade = request.riskPerTrade
    config.max_daily_trades = request.maxDailyTrades
    config.max_drawdown = request.maxDrawdown
    config.pairs = request.pairs
    config.indicators = request.indicators
    config.trading_hours = request.tradingHours
    config.news_filter = request.newsFilter
    config.trailing_stop = request.trailingStop
    config.trailing_stop_distance = request.trailingStopDistance
    config.updated_at = datetime.utcnow()
    
    # Sync config to robot
    await robot_service.sync_config(str(current_user.id), config.to_dict())
    
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action="robot_config_updated",
        user_id=current_user.id,
        category="robot",
        metadata={"enabled": request.enabled}
    )
    
    return await get_robot_config(current_user, db)


@router.post("/start")
async def start_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("robot"))
):
    """Start the trading robot"""
    config = await RobotConfig.get_by_user(db, current_user.id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot config not found"
        )
    
    if config.status == "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Robot is already running"
        )
    
    # Start robot
    try:
        await robot_service.start(str(current_user.id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start robot: {str(e)}"
        )
    
    config.enabled = True
    config.status = "running"
    config.last_started_at = datetime.utcnow()
    await db.commit()
    
    # Log
    await RobotLog.create(
        db,
        user_id=current_user.id,
        level="info",
        message="Robot started"
    )
    
    await audit_service.log(
        db,
        action="robot_started",
        user_id=current_user.id,
        category="robot"
    )
    
    return {"message": "Robot started successfully", "status": "running"}


@router.post("/stop")
async def stop_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Stop the trading robot"""
    config = await RobotConfig.get_by_user(db, current_user.id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot config not found"
        )
    
    if config.status != "running":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Robot is not running"
        )
    
    # Stop robot
    try:
        await robot_service.stop(str(current_user.id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop robot: {str(e)}"
        )
    
    config.enabled = False
    config.status = "stopped"
    config.last_stopped_at = datetime.utcnow()
    await db.commit()
    
    # Log
    await RobotLog.create(
        db,
        user_id=current_user.id,
        level="info",
        message="Robot stopped"
    )
    
    await audit_service.log(
        db,
        action="robot_stopped",
        user_id=current_user.id,
        category="robot"
    )
    
    return {"message": "Robot stopped successfully", "status": "stopped"}


@router.get("/status", response_model=RobotStatusResponse)
async def get_robot_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get robot status"""
    config = await RobotConfig.get_by_user(db, current_user.id)
    
    if not config:
        return RobotStatusResponse(
            status="not_configured",
            enabled=False,
            uptime=0,
            todayTrades=0,
            todayProfit=0.0,
            openPositions=0,
            lastActivity=None,
        )
    
    # Get live status from robot service
    live_status = await robot_service.get_status(str(current_user.id))
    
    return RobotStatusResponse(
        status=config.status,
        enabled=config.enabled,
        uptime=live_status.get("uptime", 0),
        todayTrades=live_status.get("todayTrades", 0),
        todayProfit=live_status.get("todayProfit", 0.0),
        openPositions=live_status.get("openPositions", 0),
        lastActivity=live_status.get("lastActivity"),
    )


@router.get("/logs", response_model=List[RobotLogResponse])
async def get_robot_logs(
    limit: int = 50,
    level: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get robot logs"""
    logs = await RobotLog.get_by_user(db, current_user.id, limit=limit, level=level)
    
    return [
        RobotLogResponse(
            id=str(log.id),
            level=log.level,
            message=log.message,
            metadata=log.metadata,
            createdAt=log.created_at,
        )
        for log in logs
    ]

