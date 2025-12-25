"""
Robot Service - Full CRUD API for User Robots
Manages robot configurations, instances, and parameters
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid
import hashlib
import hmac
import json
import os

# Shared imports
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from redis_client import get_redis_client
from middleware import require_auth, require_role, get_current_user
from logger import get_logger

app = FastAPI(
    title="RobotTraderHub - Robot Service",
    description="Manages trading robots, configurations, and user instances",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = get_logger("robot-service")

# HMAC secret for config signing
ROBOT_CONFIG_HMAC_SECRET = os.getenv("ROBOT_CONFIG_HMAC_SECRET", "default-secret-change-me")


# ============ Models ============

class RobotStatus(str, Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"


class RobotType(str, Enum):
    SCALPER = "scalper"
    SWING = "swing"
    GRID = "grid"
    MARTINGALE = "martingale"
    TREND_FOLLOWER = "trend_follower"
    CUSTOM = "custom"


class RobotDefinition(BaseModel):
    id: Optional[str] = None
    name: str
    description: Optional[str] = None
    robot_type: RobotType
    version: str = "1.0.0"
    price: float = 0
    is_active: bool = True
    default_config: Dict[str, Any] = {}
    locked_params: List[str] = []
    modifiable_params: List[str] = []
    supported_symbols: List[str] = []
    supported_timeframes: List[str] = []
    min_balance: float = 0
    max_risk_percent: float = 10
    created_at: Optional[datetime] = None


class UserRobotCreate(BaseModel):
    robot_definition_id: str
    broker_account_id: str
    nickname: Optional[str] = None
    config: Dict[str, Any] = {}


class UserRobotUpdate(BaseModel):
    nickname: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    status: Optional[RobotStatus] = None


class RobotConfigUpdate(BaseModel):
    timeframe: Optional[str] = None
    riskPerTrade: Optional[float] = Field(None, ge=0.1, le=10)
    maxSpread: Optional[float] = Field(None, ge=0)
    rsiPeriod: Optional[int] = Field(None, ge=2, le=100)
    rsiOverbought: Optional[float] = Field(None, ge=50, le=100)
    rsiOversold: Optional[float] = Field(None, ge=0, le=50)
    indicators: Optional[List[str]] = None
    maxTrades: Optional[int] = Field(None, ge=1, le=50)
    tradingHoursStart: Optional[int] = Field(None, ge=0, le=23)
    tradingHoursEnd: Optional[int] = Field(None, ge=0, le=23)


class UserRobot(BaseModel):
    id: str
    user_id: str
    robot_definition_id: str
    broker_account_id: str
    nickname: Optional[str] = None
    status: RobotStatus
    config: Dict[str, Any]
    config_hash: str
    config_signature: str
    last_sync_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class RobotInstance(BaseModel):
    id: str
    user_robot_id: str
    vm_id: Optional[str] = None
    mt5_account: str
    magic_number: int
    status: RobotStatus
    last_heartbeat: Optional[datetime] = None
    current_pnl: float = 0
    total_trades: int = 0
    created_at: datetime


class RobotStats(BaseModel):
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0
    total_pnl: float = 0
    max_drawdown: float = 0
    sharpe_ratio: Optional[float] = None
    avg_trade_duration: Optional[float] = None


# ============ Helper Functions ============

def generate_config_hash(config: Dict[str, Any]) -> str:
    """Generate SHA256 hash of configuration"""
    config_str = json.dumps(config, sort_keys=True)
    return hashlib.sha256(config_str.encode()).hexdigest()


def generate_config_signature(config: Dict[str, Any], config_hash: str) -> str:
    """Generate HMAC signature for configuration"""
    message = f"{config_hash}:{json.dumps(config, sort_keys=True)}"
    return hmac.new(
        ROBOT_CONFIG_HMAC_SECRET.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()


def validate_config_signature(config: Dict[str, Any], config_hash: str, signature: str) -> bool:
    """Validate that configuration hasn't been tampered with"""
    expected_signature = generate_config_signature(config, config_hash)
    return hmac.compare_digest(signature, expected_signature)


def sanitize_config(config: Dict[str, Any], robot_def: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize config, removing any locked parameters"""
    locked_params = robot_def.get("locked_params", [])
    modifiable_params = robot_def.get("modifiable_params", [])
    default_config = robot_def.get("default_config", {})
    
    sanitized = {}
    
    # Start with defaults
    for key, value in default_config.items():
        sanitized[key] = value
    
    # Only apply modifiable params from user config
    for key, value in config.items():
        if key in modifiable_params and key not in locked_params:
            sanitized[key] = value
    
    return sanitized


# ============ Robot Definitions (Admin) ============

@app.get("/api/robots/definitions", response_model=List[RobotDefinition])
async def list_robot_definitions(
    active_only: bool = Query(True),
    robot_type: Optional[RobotType] = None,
    current_user: dict = Depends(get_current_user)
):
    """List all available robot definitions"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM robot_definitions WHERE 1=1"
        params = []
        
        if active_only:
            query += " AND is_active = true"
        
        if robot_type:
            query += " AND robot_type = $" + str(len(params) + 1)
            params.append(robot_type.value)
        
        query += " ORDER BY created_at DESC"
        
        rows = await conn.fetch(query, *params)
        return [RobotDefinition(**dict(row)) for row in rows]
    finally:
        await conn.close()


@app.post("/api/admin/robots/definitions", response_model=RobotDefinition)
async def create_robot_definition(
    definition: RobotDefinition,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Create a new robot definition (Admin only)"""
    conn = await get_db_connection()
    try:
        definition.id = str(uuid.uuid4())
        definition.created_at = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO robot_definitions 
            (id, name, description, robot_type, version, price, is_active,
             default_config, locked_params, modifiable_params, supported_symbols,
             supported_timeframes, min_balance, max_risk_percent, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
        """,
            definition.id, definition.name, definition.description,
            definition.robot_type.value, definition.version, definition.price,
            definition.is_active, json.dumps(definition.default_config),
            definition.locked_params, definition.modifiable_params,
            definition.supported_symbols, definition.supported_timeframes,
            definition.min_balance, definition.max_risk_percent, definition.created_at
        )
        
        logger.info(f"Created robot definition: {definition.name}")
        return definition
    finally:
        await conn.close()


@app.get("/api/robots/definitions/{definition_id}", response_model=RobotDefinition)
async def get_robot_definition(
    definition_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific robot definition"""
    conn = await get_db_connection()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM robot_definitions WHERE id = $1",
            definition_id
        )
        if not row:
            raise HTTPException(status_code=404, detail="Robot definition not found")
        return RobotDefinition(**dict(row))
    finally:
        await conn.close()


# ============ User Robots ============

@app.get("/api/me/robots", response_model=List[UserRobot])
async def list_my_robots(
    status: Optional[RobotStatus] = None,
    current_user: dict = Depends(get_current_user)
):
    """List all robots for the current user"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM user_robots WHERE user_id = $1"
        params = [current_user["id"]]
        
        if status:
            query += " AND status = $2"
            params.append(status.value)
        
        query += " ORDER BY created_at DESC"
        
        rows = await conn.fetch(query, *params)
        return [UserRobot(**dict(row)) for row in rows]
    finally:
        await conn.close()


@app.post("/api/me/robots", response_model=UserRobot)
async def create_user_robot(
    robot_data: UserRobotCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new robot instance for the user"""
    conn = await get_db_connection()
    try:
        # Verify robot definition exists and user has entitlement
        robot_def = await conn.fetchrow(
            "SELECT * FROM robot_definitions WHERE id = $1 AND is_active = true",
            robot_data.robot_definition_id
        )
        if not robot_def:
            raise HTTPException(status_code=404, detail="Robot definition not found")
        
        robot_def = dict(robot_def)
        
        # Check entitlement
        entitlement = await conn.fetchrow("""
            SELECT * FROM entitlements 
            WHERE user_id = $1 AND product_type = 'robot' AND product_id = $2
            AND (expires_at IS NULL OR expires_at > NOW())
        """, current_user["id"], robot_data.robot_definition_id)
        
        if not entitlement and current_user.get("role") not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="You don't have access to this robot")
        
        # Sanitize and prepare config
        sanitized_config = sanitize_config(robot_data.config, robot_def)
        config_hash = generate_config_hash(sanitized_config)
        config_signature = generate_config_signature(sanitized_config, config_hash)
        
        robot_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO user_robots 
            (id, user_id, robot_definition_id, broker_account_id, nickname,
             status, config, config_hash, config_signature, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        """,
            robot_id, current_user["id"], robot_data.robot_definition_id,
            robot_data.broker_account_id, robot_data.nickname,
            RobotStatus.INACTIVE.value, json.dumps(sanitized_config),
            config_hash, config_signature, now, now
        )
        
        logger.info(f"Created user robot {robot_id} for user {current_user['id']}")
        
        return UserRobot(
            id=robot_id,
            user_id=current_user["id"],
            robot_definition_id=robot_data.robot_definition_id,
            broker_account_id=robot_data.broker_account_id,
            nickname=robot_data.nickname,
            status=RobotStatus.INACTIVE,
            config=sanitized_config,
            config_hash=config_hash,
            config_signature=config_signature,
            created_at=now,
            updated_at=now
        )
    finally:
        await conn.close()


@app.get("/api/me/robots/{robot_id}", response_model=UserRobot)
async def get_my_robot(
    robot_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific robot for the current user"""
    conn = await get_db_connection()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not row:
            raise HTTPException(status_code=404, detail="Robot not found")
        return UserRobot(**dict(row))
    finally:
        await conn.close()


@app.patch("/api/me/robots/{robot_id}", response_model=UserRobot)
async def update_my_robot(
    robot_id: str,
    update_data: UserRobotUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a user's robot configuration"""
    conn = await get_db_connection()
    try:
        # Get existing robot
        robot = await conn.fetchrow(
            "SELECT ur.*, rd.default_config, rd.locked_params, rd.modifiable_params "
            "FROM user_robots ur "
            "JOIN robot_definitions rd ON ur.robot_definition_id = rd.id "
            "WHERE ur.id = $1 AND ur.user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        robot = dict(robot)
        updates = []
        params = []
        param_count = 1
        
        if update_data.nickname is not None:
            updates.append(f"nickname = ${param_count}")
            params.append(update_data.nickname)
            param_count += 1
        
        if update_data.status is not None:
            updates.append(f"status = ${param_count}")
            params.append(update_data.status.value)
            param_count += 1
        
        if update_data.config is not None:
            # Sanitize new config
            current_config = json.loads(robot["config"]) if isinstance(robot["config"], str) else robot["config"]
            merged_config = {**current_config, **update_data.config}
            
            robot_def = {
                "default_config": robot["default_config"],
                "locked_params": robot["locked_params"],
                "modifiable_params": robot["modifiable_params"]
            }
            
            sanitized_config = sanitize_config(merged_config, robot_def)
            config_hash = generate_config_hash(sanitized_config)
            config_signature = generate_config_signature(sanitized_config, config_hash)
            
            updates.append(f"config = ${param_count}")
            params.append(json.dumps(sanitized_config))
            param_count += 1
            
            updates.append(f"config_hash = ${param_count}")
            params.append(config_hash)
            param_count += 1
            
            updates.append(f"config_signature = ${param_count}")
            params.append(config_signature)
            param_count += 1
        
        if updates:
            updates.append(f"updated_at = ${param_count}")
            params.append(datetime.utcnow())
            param_count += 1
            
            params.append(robot_id)
            params.append(current_user["id"])
            
            query = f"""
                UPDATE user_robots SET {', '.join(updates)}
                WHERE id = ${param_count} AND user_id = ${param_count + 1}
                RETURNING *
            """
            
            row = await conn.fetchrow(query, *params)
            logger.info(f"Updated robot {robot_id} for user {current_user['id']}")
            return UserRobot(**dict(row))
        
        return UserRobot(**robot)
    finally:
        await conn.close()


@app.delete("/api/me/robots/{robot_id}")
async def delete_my_robot(
    robot_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a user's robot"""
    conn = await get_db_connection()
    try:
        # Check if robot exists and belongs to user
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        # Check if robot is active
        if robot["status"] == RobotStatus.ACTIVE.value:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete an active robot. Stop it first."
            )
        
        # Delete robot instances first
        await conn.execute(
            "DELETE FROM robot_instances WHERE user_robot_id = $1",
            robot_id
        )
        
        # Delete the robot
        await conn.execute(
            "DELETE FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        
        logger.info(f"Deleted robot {robot_id} for user {current_user['id']}")
        return {"message": "Robot deleted successfully"}
    finally:
        await conn.close()


# ============ Robot Control ============

@app.post("/api/me/robots/{robot_id}/start")
async def start_robot(
    robot_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Start a robot"""
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        if robot["status"] == RobotStatus.ACTIVE.value:
            raise HTTPException(status_code=400, detail="Robot is already running")
        
        # Update status
        await conn.execute(
            "UPDATE user_robots SET status = $1, updated_at = $2 WHERE id = $3",
            RobotStatus.ACTIVE.value, datetime.utcnow(), robot_id
        )
        
        # Publish to Redis for MT5 bridge to pick up
        redis = await get_redis_client()
        await redis.publish("robot_commands", json.dumps({
            "command": "start",
            "robot_id": robot_id,
            "user_id": current_user["id"],
            "config": json.loads(robot["config"]) if isinstance(robot["config"], str) else robot["config"]
        }))
        
        logger.info(f"Started robot {robot_id} for user {current_user['id']}")
        return {"message": "Robot started successfully", "status": "active"}
    finally:
        await conn.close()


@app.post("/api/me/robots/{robot_id}/stop")
async def stop_robot(
    robot_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Stop a robot"""
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        if robot["status"] != RobotStatus.ACTIVE.value:
            raise HTTPException(status_code=400, detail="Robot is not running")
        
        # Update status
        await conn.execute(
            "UPDATE user_robots SET status = $1, updated_at = $2 WHERE id = $3",
            RobotStatus.INACTIVE.value, datetime.utcnow(), robot_id
        )
        
        # Publish to Redis
        redis = await get_redis_client()
        await redis.publish("robot_commands", json.dumps({
            "command": "stop",
            "robot_id": robot_id,
            "user_id": current_user["id"]
        }))
        
        logger.info(f"Stopped robot {robot_id} for user {current_user['id']}")
        return {"message": "Robot stopped successfully", "status": "inactive"}
    finally:
        await conn.close()


@app.post("/api/me/robots/{robot_id}/pause")
async def pause_robot(
    robot_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Pause a robot (stops new trades but keeps existing ones)"""
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        await conn.execute(
            "UPDATE user_robots SET status = $1, updated_at = $2 WHERE id = $3",
            RobotStatus.PAUSED.value, datetime.utcnow(), robot_id
        )
        
        redis = await get_redis_client()
        await redis.publish("robot_commands", json.dumps({
            "command": "pause",
            "robot_id": robot_id,
            "user_id": current_user["id"]
        }))
        
        return {"message": "Robot paused successfully", "status": "paused"}
    finally:
        await conn.close()


# ============ Robot Statistics ============

@app.get("/api/me/robots/{robot_id}/stats", response_model=RobotStats)
async def get_robot_stats(
    robot_id: str,
    period: str = Query("all", regex="^(today|week|month|year|all)$"),
    current_user: dict = Depends(get_current_user)
):
    """Get robot performance statistics"""
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1 AND user_id = $2",
            robot_id, current_user["id"]
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        # Build date filter
        date_filter = ""
        if period == "today":
            date_filter = "AND DATE(closed_at) = CURRENT_DATE"
        elif period == "week":
            date_filter = "AND closed_at >= CURRENT_DATE - INTERVAL '7 days'"
        elif period == "month":
            date_filter = "AND closed_at >= CURRENT_DATE - INTERVAL '30 days'"
        elif period == "year":
            date_filter = "AND closed_at >= CURRENT_DATE - INTERVAL '365 days'"
        
        stats = await conn.fetchrow(f"""
            SELECT 
                COUNT(*) as total_trades,
                COUNT(*) FILTER (WHERE profit > 0) as winning_trades,
                COUNT(*) FILTER (WHERE profit < 0) as losing_trades,
                COALESCE(SUM(profit), 0) as total_pnl,
                COALESCE(AVG(EXTRACT(EPOCH FROM (closed_at - opened_at))), 0) as avg_duration
            FROM trades
            WHERE robot_id = $1 AND status = 'closed' {date_filter}
        """, robot_id)
        
        total = stats["total_trades"] or 0
        wins = stats["winning_trades"] or 0
        
        return RobotStats(
            total_trades=total,
            winning_trades=wins,
            losing_trades=stats["losing_trades"] or 0,
            win_rate=(wins / total * 100) if total > 0 else 0,
            total_pnl=float(stats["total_pnl"] or 0),
            avg_trade_duration=float(stats["avg_duration"] or 0)
        )
    finally:
        await conn.close()


# ============ Admin Endpoints ============

@app.get("/api/admin/robots", response_model=List[UserRobot])
async def admin_list_all_robots(
    user_id: Optional[str] = None,
    status: Optional[RobotStatus] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: List all user robots"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM user_robots WHERE 1=1"
        params = []
        param_count = 1
        
        if user_id:
            query += f" AND user_id = ${param_count}"
            params.append(user_id)
            param_count += 1
        
        if status:
            query += f" AND status = ${param_count}"
            params.append(status.value)
            param_count += 1
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count} OFFSET ${param_count + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [UserRobot(**dict(row)) for row in rows]
    finally:
        await conn.close()


@app.post("/api/admin/robots/{robot_id}/force-stop")
async def admin_force_stop_robot(
    robot_id: str,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Force stop any robot"""
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT * FROM user_robots WHERE id = $1",
            robot_id
        )
        if not robot:
            raise HTTPException(status_code=404, detail="Robot not found")
        
        await conn.execute(
            "UPDATE user_robots SET status = $1, updated_at = $2 WHERE id = $3",
            RobotStatus.INACTIVE.value, datetime.utcnow(), robot_id
        )
        
        redis = await get_redis_client()
        await redis.publish("robot_commands", json.dumps({
            "command": "force_stop",
            "robot_id": robot_id,
            "admin_id": current_user["id"]
        }))
        
        logger.warning(f"Admin {current_user['id']} force-stopped robot {robot_id}")
        return {"message": "Robot force-stopped successfully"}
    finally:
        await conn.close()


# ============ Config Validation for EA ============

@app.post("/api/robots/validate-config")
async def validate_robot_config(
    robot_id: str,
    config_hash: str,
    signature: str
):
    """
    Endpoint for MT5 EA to validate configuration hasn't been tampered with.
    Called by the EA before applying any config changes.
    """
    conn = await get_db_connection()
    try:
        robot = await conn.fetchrow(
            "SELECT config, config_hash, config_signature FROM user_robots WHERE id = $1",
            robot_id
        )
        if not robot:
            return {"valid": False, "error": "Robot not found"}
        
        # Verify the hash and signature match what we have stored
        if robot["config_hash"] != config_hash:
            return {"valid": False, "error": "Config hash mismatch"}
        
        if robot["config_signature"] != signature:
            return {"valid": False, "error": "Invalid signature"}
        
        # Also verify the signature is correct
        config = json.loads(robot["config"]) if isinstance(robot["config"], str) else robot["config"]
        if not validate_config_signature(config, config_hash, signature):
            return {"valid": False, "error": "Signature verification failed"}
        
        return {"valid": True, "config": config}
    finally:
        await conn.close()


# ============ Health Check ============

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "robot-service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)

