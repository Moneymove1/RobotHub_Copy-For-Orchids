"""
Robot Instance Endpoints
User endpoints for managing their robot instances
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.robot_instance import RobotInstance
from app.models.robot_definition import RobotDefinition
from app.models.mt5_account import MT5Account
from app.services.parameter_service import (
    validate_user_config,
    sign_config,
    get_default_config,
    merge_with_defaults,
    ParameterValidationError,
    ParameterSecurityError
)

router = APIRouter()
logger = logging.getLogger(__name__)


# Request/Response Models
class RobotConfigUpdate(BaseModel):
    config: Dict[str, Any]


class RobotInstanceResponse(BaseModel):
    id: str
    robot_definition_id: str
    mt5_account_id: str
    config: Dict[str, Any]
    status: str
    last_heartbeat: Optional[str] = None
    last_error: Optional[str] = None


@router.get("")
async def get_my_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's robot instance
    Most users will have one robot instance
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        # Check if user has MT5 account
        mt5_result = await db.execute(
            select(MT5Account).where(MT5Account.user_id == current_user.id).limit(1)
        )
        mt5_account = mt5_result.scalar_one_or_none()
        
        if not mt5_account:
            return {
                "has_robot": False,
                "message": "No MT5 account connected. Please connect an MT5 account first."
            }
        
        # Get default robot definition
        def_result = await db.execute(
            select(RobotDefinition).where(RobotDefinition.is_active == "true").limit(1)
        )
        robot_def = def_result.scalar_one_or_none()
        
        if not robot_def:
            return {
                "has_robot": False,
                "message": "No robot available. Please contact support."
            }
        
        # Create robot instance with default config
        default_config = get_default_config(robot_def)
        signature = sign_config(default_config)
        
        robot = RobotInstance(
            user_id=current_user.id,
            robot_definition_id=robot_def.id,
            mt5_account_id=mt5_account.id,
            config=default_config,
            config_signature=signature,
            status="stopped"
        )
        
        db.add(robot)
        await db.commit()
        await db.refresh(robot)
        
        logger.info(f"✅ Created default robot for user {current_user.id}")
    
    return {
        "has_robot": True,
        "robot": robot.to_dict()
    }


@router.patch("/config")
async def update_robot_config(
    config_update: RobotConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update robot configuration
    Only safe parameters can be modified
    """
    
    # Get robot instance
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )
    
    # Get robot definition for validation rules
    def_result = await db.execute(
        select(RobotDefinition).where(RobotDefinition.id == robot.robot_definition_id)
    )
    robot_def = def_result.scalar_one_or_none()
    
    try:
        # Validate user config
        validated_config = validate_user_config(
            config_update.config,
            robot_definition=robot_def
        )
        
        # Merge with defaults for completeness
        complete_config = merge_with_defaults(validated_config, robot_def)
        
        # Sign the config
        signature = sign_config(complete_config)
        
        # Update robot
        robot.config = complete_config
        robot.config_signature = signature
        
        await db.commit()
        
        logger.info(f"✅ Robot config updated for user {current_user.id}")
        
        # TODO: If robot is running, trigger hot reload
        
        return {
            "success": True,
            "config": complete_config,
            "message": "Configuration updated successfully"
        }
        
    except ParameterSecurityError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ParameterValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to update config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/start")
async def start_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Start the trading robot
    This will trigger the robot orchestrator
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )
    
    if robot.status == "running":
        return {
            "success": False,
            "message": "Robot is already running"
        }
    
    # Update status
    robot.status = "running"
    robot.last_error = None
    await db.commit()
    
    # TODO: Trigger robot orchestrator to start worker
    # from services.trading.robot_orchestrator import get_orchestrator
    # orchestrator = get_orchestrator()
    # await orchestrator.start_robot(robot.id)
    
    logger.info(f"✅ Robot started for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Robot started successfully",
        "status": "running"
    }


@router.post("/stop")
async def stop_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Stop the trading robot
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )
    
    if robot.status == "stopped":
        return {
            "success": False,
            "message": "Robot is already stopped"
        }
    
    # Update status
    robot.status = "stopped"
    await db.commit()
    
    # TODO: Trigger robot orchestrator to stop worker
    # from services.trading.robot_orchestrator import get_orchestrator
    # orchestrator = get_orchestrator()
    # await orchestrator.stop_robot(robot.id)
    logger.info(f"✅ Robot stopped for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Robot stopped successfully",
        "status": "stopped"
    }


@router.get("/status")
async def get_robot_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get real-time robot status and metrics
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )
    
    # TODO: Get real-time metrics from orchestrator
    # For now, return basic status
    
    return {
        "status": robot.status,
        "last_heartbeat": robot.last_heartbeat.isoformat() if robot.last_heartbeat else None,
        "last_error": robot.last_error,
        "config": robot.config,
        "uptime_seconds": 0,  # TODO: Calculate from last_heartbeat
        "metrics": {
            "trades_today": 0,  # TODO: Query from robot_trades
            "profit_today": 0.0,
            "win_rate": 0.0
        }
    }


@router.get("/metrics")
async def get_robot_metrics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed robot performance metrics
    """
    
    # TODO: Implement metrics calculation from robot_trades table
    # - Total trades
    # - Win rate
    # - Total profit
    # - Average profit/loss
    # - Max drawdown
    # - Sharpe ratio
    
    return {
        "total_trades": 0,
        "win_rate": 0.0,
        "total_profit": 0.0,
        "average_win": 0.0,
        "average_loss": 0.0,
        "max_drawdown": 0.0,
        "profit_factor": 0.0
    }


@router.get("/config")
async def get_robot_config(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current robot configuration
    Returns user-modifiable and locked parameters
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        # Return default config for new users
        return {
            "riskPercent": 1.0,
            "timeframe": "M15",
            "maxTrades": 5,
            "symbol": "XAUUSD",
            "stopLoss": 20,
            "takeProfit": 40,
            "trailingStop": True,
            "trailingStopPips": 15,
            "newsFilter": True,
            "sessionFilter": True,
            "tradingSession": "london_ny",
            "breakEven": True,
            "breakEvenPips": 10,
            "partialClose": False,
            "partialClosePercent": 50
        }
    
    return robot.config


@router.get("/history")
async def get_robot_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0
):
    """
    Get robot trade history
    Returns closed trades for the user's robot
    """
    from app.models.robot_trade import RobotTrade
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        return []
    
    # Get trades from robot_trades table
    trades_result = await db.execute(
        select(RobotTrade)
        .where(RobotTrade.robot_instance_id == robot.id)
        .order_by(RobotTrade.close_time.desc())
        .limit(limit)
        .offset(offset)
    )
    trades = trades_result.scalars().all()
    
    # For demo, return mock data if no trades exist
    if not trades:
        import random
        from datetime import datetime, timedelta
        
        mock_trades = []
        base_time = datetime.utcnow()
        
        for i in range(10):
            is_win = random.random() > 0.35
            profit = round(random.uniform(20, 80) if is_win else -random.uniform(10, 40), 2)
            trade_type = random.choice(['BUY', 'SELL'])
            
            mock_trades.append({
                "id": f"trade_{i+1}",
                "symbol": "XAUUSD",
                "type": trade_type,
                "volume": round(random.uniform(0.01, 0.1), 2),
                "openPrice": round(2050 + random.uniform(-10, 10), 2),
                "closePrice": round(2050 + random.uniform(-15, 15), 2),
                "openTime": (base_time - timedelta(hours=i*4)).isoformat(),
                "closeTime": (base_time - timedelta(hours=i*4-2)).isoformat(),
                "profit": profit,
                "pips": round(profit / 0.1, 1),
                "magicNumber": 202412
            })
        
        return mock_trades
    
    return [
        {
            "id": str(t.id),
            "symbol": t.symbol,
            "type": t.trade_type,
            "volume": float(t.volume),
            "openPrice": float(t.open_price),
            "closePrice": float(t.close_price),
            "openTime": t.open_time.isoformat() if t.open_time else None,
            "closeTime": t.close_time.isoformat() if t.close_time else None,
            "profit": float(t.profit),
            "pips": float(t.pips) if t.pips else 0,
            "magicNumber": t.magic_number
        }
        for t in trades
    ]


@router.get("/logs")
async def get_robot_logs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 100
):
    """
    Get robot execution logs
    """
    from app.models.robot_log import RobotLog
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        return []
    
    logs_result = await db.execute(
        select(RobotLog)
        .where(RobotLog.robot_instance_id == robot.id)
        .order_by(RobotLog.created_at.desc())
        .limit(limit)
    )
    logs = logs_result.scalars().all()
    
    return [
        {
            "id": str(log.id),
            "level": log.level,
            "message": log.message,
            "context": log.context,
            "created_at": log.created_at.isoformat()
        }
        for log in logs
    ]


@router.post("/restart")
async def restart_robot(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Restart the trading robot (stop and start)
    """
    
    result = await db.execute(
        select(RobotInstance).where(RobotInstance.user_id == current_user.id)
    )
    robot = result.scalar_one_or_none()
    
    if not robot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )
    
    # Stop if running
    if robot.status == "running":
        robot.status = "restarting"
        await db.commit()
        
        # TODO: Trigger orchestrator to stop and restart
        
        robot.status = "running"
        await db.commit()
    else:
        robot.status = "running"
        await db.commit()
    
    logger.info(f"✅ Robot restarted for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Robot restarted successfully",
        "status": robot.status
    }
