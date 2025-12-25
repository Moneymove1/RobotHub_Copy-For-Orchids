"""
Copy Trading Service - Social Trading API
Manages trader profiles, copy relationships, and trade copying
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum
import uuid
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from redis_client import get_redis_client
from middleware import require_auth, get_current_user
from logger import get_logger

app = FastAPI(
    title="RobotTraderHub - Copy Trading Service",
    description="Social trading and copy trading functionality",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = get_logger("copy-trading-service")


# ============ Models ============

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class CopyStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"


class TraderProfileCreate(BaseModel):
    display_name: str = Field(..., min_length=3, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    min_copy_amount: float = Field(100, ge=50)


class TraderProfileUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=3, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    min_copy_amount: Optional[float] = Field(None, ge=50)
    accepts_followers: Optional[bool] = None
    is_visible: Optional[bool] = None


class TraderProfile(BaseModel):
    id: str
    user_id: str
    display_name: str
    bio: Optional[str] = None
    profit_percent: float = 0
    win_rate: float = 0
    total_trades: int = 0
    max_drawdown: float = 0
    risk_level: RiskLevel = RiskLevel.MEDIUM
    followers_count: int = 0
    trading_symbols: List[str] = []
    is_verified: bool = False
    created_at: datetime


class CopyRelationshipCreate(BaseModel):
    trader_id: str
    copy_ratio: float = Field(1.0, gt=0, le=2.0)
    max_risk_per_trade: float = Field(2.0, gt=0, le=10)
    max_drawdown_percent: float = Field(20, gt=0, le=50)


class CopyRelationshipUpdate(BaseModel):
    copy_ratio: Optional[float] = Field(None, gt=0, le=2.0)
    max_risk_per_trade: Optional[float] = Field(None, gt=0, le=10)
    max_drawdown_percent: Optional[float] = Field(None, gt=0, le=50)
    status: Optional[CopyStatus] = None


class CopyRelationship(BaseModel):
    id: str
    trader_id: str
    trader_name: str
    copy_ratio: float
    max_risk_per_trade: float
    max_drawdown_percent: float
    status: CopyStatus
    total_copied_trades: int = 0
    total_pnl: float = 0
    created_at: datetime


class LeaderboardEntry(BaseModel):
    rank: int
    trader_id: str
    display_name: str
    profit_percent: float
    win_rate: float
    total_trades: int
    followers_count: int
    max_drawdown: float
    risk_level: RiskLevel


# ============ Trader Profiles ============

@app.get("/api/traders", response_model=List[TraderProfile])
async def list_traders(
    risk_level: Optional[RiskLevel] = None,
    min_profit: float = Query(0),
    sort_by: str = Query("profit_percent", regex="^(profit_percent|win_rate|followers_count)$"),
    limit: int = Query(20, le=100),
    offset: int = 0
):
    """List traders available for copying"""
    conn = await get_db_connection()
    try:
        query = """
            SELECT * FROM trader_profiles 
            WHERE is_visible = TRUE AND accepts_followers = TRUE
        """
        params = []
        param_count = 1
        
        if risk_level:
            query += f" AND risk_level = ${param_count}"
            params.append(risk_level.value)
            param_count += 1
        
        if min_profit > 0:
            query += f" AND profit_percent >= ${param_count}"
            params.append(min_profit)
            param_count += 1
        
        query += f" ORDER BY {sort_by} DESC LIMIT ${param_count} OFFSET ${param_count + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [TraderProfile(**dict(row)) for row in rows]
    finally:
        await conn.close()


@app.get("/api/traders/{trader_id}", response_model=TraderProfile)
async def get_trader(trader_id: str):
    """Get a specific trader profile"""
    conn = await get_db_connection()
    try:
        row = await conn.fetchrow(
            "SELECT * FROM trader_profiles WHERE id = $1 AND is_visible = TRUE",
            trader_id
        )
        if not row:
            raise HTTPException(status_code=404, detail="Trader not found")
        return TraderProfile(**dict(row))
    finally:
        await conn.close()


@app.post("/api/me/trader-profile", response_model=TraderProfile)
async def create_trader_profile(
    profile_data: TraderProfileCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a trader profile for the current user"""
    conn = await get_db_connection()
    try:
        # Check if profile already exists
        existing = await conn.fetchrow(
            "SELECT id FROM trader_profiles WHERE user_id = $1",
            current_user["id"]
        )
        if existing:
            raise HTTPException(status_code=400, detail="Trader profile already exists")
        
        profile_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO trader_profiles 
            (id, user_id, display_name, bio, min_copy_amount, created_at)
            VALUES ($1, $2, $3, $4, $5, $6)
        """, profile_id, current_user["id"], profile_data.display_name,
            profile_data.bio, profile_data.min_copy_amount, now)
        
        return TraderProfile(
            id=profile_id,
            user_id=current_user["id"],
            display_name=profile_data.display_name,
            bio=profile_data.bio,
            created_at=now
        )
    finally:
        await conn.close()


@app.patch("/api/me/trader-profile", response_model=TraderProfile)
async def update_trader_profile(
    update_data: TraderProfileUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update the current user's trader profile"""
    conn = await get_db_connection()
    try:
        profile = await conn.fetchrow(
            "SELECT * FROM trader_profiles WHERE user_id = $1",
            current_user["id"]
        )
        if not profile:
            raise HTTPException(status_code=404, detail="Trader profile not found")
        
        updates = []
        params = []
        param_count = 1
        
        for field, value in update_data.dict(exclude_unset=True).items():
            if value is not None:
                updates.append(f"{field} = ${param_count}")
                params.append(value)
                param_count += 1
        
        if updates:
            updates.append(f"updated_at = ${param_count}")
            params.append(datetime.utcnow())
            param_count += 1
            
            params.append(current_user["id"])
            
            query = f"""
                UPDATE trader_profiles 
                SET {', '.join(updates)}
                WHERE user_id = ${param_count}
                RETURNING *
            """
            
            row = await conn.fetchrow(query, *params)
            return TraderProfile(**dict(row))
        
        return TraderProfile(**dict(profile))
    finally:
        await conn.close()


# ============ Copy Relationships ============

@app.get("/api/me/following", response_model=List[CopyRelationship])
async def get_my_following(
    status: Optional[CopyStatus] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get traders the current user is copying"""
    conn = await get_db_connection()
    try:
        query = """
            SELECT cr.*, tp.display_name as trader_name
            FROM copy_relationships cr
            JOIN trader_profiles tp ON cr.trader_id = tp.id
            WHERE cr.copier_id = $1
        """
        params = [current_user["id"]]
        
        if status:
            query += " AND cr.status = $2"
            params.append(status.value)
        
        query += " ORDER BY cr.created_at DESC"
        
        rows = await conn.fetch(query, *params)
        return [CopyRelationship(**dict(row)) for row in rows]
    finally:
        await conn.close()


@app.post("/api/copy-trading/follow", response_model=CopyRelationship)
async def follow_trader(
    data: CopyRelationshipCreate,
    current_user: dict = Depends(get_current_user)
):
    """Start copying a trader"""
    conn = await get_db_connection()
    try:
        # Verify trader exists and accepts followers
        trader = await conn.fetchrow("""
            SELECT * FROM trader_profiles 
            WHERE id = $1 AND is_visible = TRUE AND accepts_followers = TRUE
        """, data.trader_id)
        
        if not trader:
            raise HTTPException(status_code=404, detail="Trader not found or not accepting followers")
        
        if trader["user_id"] == current_user["id"]:
            raise HTTPException(status_code=400, detail="Cannot copy your own trades")
        
        # Check if already following
        existing = await conn.fetchrow(
            "SELECT * FROM copy_relationships WHERE copier_id = $1 AND trader_id = $2",
            current_user["id"], data.trader_id
        )
        
        if existing:
            if existing["status"] == CopyStatus.ACTIVE.value:
                raise HTTPException(status_code=400, detail="Already following this trader")
            # Reactivate stopped relationship
            await conn.execute("""
                UPDATE copy_relationships 
                SET status = 'active', copy_ratio = $1, max_risk_per_trade = $2,
                    max_drawdown_percent = $3, updated_at = NOW()
                WHERE id = $4
            """, data.copy_ratio, data.max_risk_per_trade, data.max_drawdown_percent, existing["id"])
            
            return CopyRelationship(
                id=existing["id"],
                trader_id=data.trader_id,
                trader_name=trader["display_name"],
                copy_ratio=data.copy_ratio,
                max_risk_per_trade=data.max_risk_per_trade,
                max_drawdown_percent=data.max_drawdown_percent,
                status=CopyStatus.ACTIVE,
                created_at=existing["created_at"]
            )
        
        # Create new relationship
        rel_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO copy_relationships 
            (id, copier_id, trader_id, copy_ratio, max_risk_per_trade, max_drawdown_percent, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, rel_id, current_user["id"], data.trader_id, data.copy_ratio,
            data.max_risk_per_trade, data.max_drawdown_percent, now)
        
        logger.info(f"User {current_user['id']} started copying trader {data.trader_id}")
        
        return CopyRelationship(
            id=rel_id,
            trader_id=data.trader_id,
            trader_name=trader["display_name"],
            copy_ratio=data.copy_ratio,
            max_risk_per_trade=data.max_risk_per_trade,
            max_drawdown_percent=data.max_drawdown_percent,
            status=CopyStatus.ACTIVE,
            created_at=now
        )
    finally:
        await conn.close()


@app.patch("/api/copy-trading/following/{relationship_id}")
async def update_copy_relationship(
    relationship_id: str,
    update_data: CopyRelationshipUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update copy relationship settings"""
    conn = await get_db_connection()
    try:
        rel = await conn.fetchrow(
            "SELECT * FROM copy_relationships WHERE id = $1 AND copier_id = $2",
            relationship_id, current_user["id"]
        )
        
        if not rel:
            raise HTTPException(status_code=404, detail="Copy relationship not found")
        
        updates = []
        params = []
        param_count = 1
        
        for field, value in update_data.dict(exclude_unset=True).items():
            if value is not None:
                if field == "status":
                    value = value.value
                updates.append(f"{field} = ${param_count}")
                params.append(value)
                param_count += 1
        
        if updates:
            updates.append(f"updated_at = ${param_count}")
            params.append(datetime.utcnow())
            param_count += 1
            
            params.append(relationship_id)
            
            query = f"UPDATE copy_relationships SET {', '.join(updates)} WHERE id = ${param_count}"
            await conn.execute(query, *params)
        
        return {"message": "Updated successfully"}
    finally:
        await conn.close()


@app.delete("/api/copy-trading/following/{relationship_id}")
async def stop_copying(
    relationship_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Stop copying a trader"""
    conn = await get_db_connection()
    try:
        rel = await conn.fetchrow(
            "SELECT * FROM copy_relationships WHERE id = $1 AND copier_id = $2",
            relationship_id, current_user["id"]
        )
        
        if not rel:
            raise HTTPException(status_code=404, detail="Copy relationship not found")
        
        await conn.execute("""
            UPDATE copy_relationships 
            SET status = 'stopped', stopped_at = NOW(), updated_at = NOW()
            WHERE id = $1
        """, relationship_id)
        
        logger.info(f"User {current_user['id']} stopped copying relationship {relationship_id}")
        
        return {"message": "Stopped copying successfully"}
    finally:
        await conn.close()


# ============ Leaderboard ============

@app.get("/api/leaderboard", response_model=List[LeaderboardEntry])
async def get_leaderboard(
    period: str = Query("month", regex="^(week|month|quarter|year|all)$"),
    limit: int = Query(50, le=100)
):
    """Get trader leaderboard"""
    conn = await get_db_connection()
    try:
        # For simplicity, using trader_profiles directly
        # In production, use pre-calculated trader_leaderboard table
        rows = await conn.fetch("""
            SELECT 
                tp.*,
                ROW_NUMBER() OVER (ORDER BY tp.profit_percent DESC) as rank
            FROM trader_profiles tp
            WHERE tp.is_visible = TRUE
            ORDER BY tp.profit_percent DESC
            LIMIT $1
        """, limit)
        
        return [
            LeaderboardEntry(
                rank=row["rank"],
                trader_id=row["id"],
                display_name=row["display_name"],
                profit_percent=row["profit_percent"] or 0,
                win_rate=row["win_rate"] or 0,
                total_trades=row["total_trades"] or 0,
                followers_count=row["followers_count"] or 0,
                max_drawdown=row["max_drawdown"] or 0,
                risk_level=RiskLevel(row["risk_level"])
            )
            for row in rows
        ]
    finally:
        await conn.close()


# ============ Health Check ============

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "copy-trading-service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)

