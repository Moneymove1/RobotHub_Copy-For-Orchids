"""
Trading Service Main Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from trading_service import TradingService
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.database import db
from shared.redis_client import redis_client

load_dotenv()

app = FastAPI(
    title="Trading Service",
    version="1.0.0",
    description="Trading operations and statistics service for RobotTraderHub",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class CreateTradeRequest(BaseModel):
    user_id: str
    robot_id: str = None
    symbol: str
    direction: str
    trade_type: str = "manual"
    entry_price: float
    volume: float
    take_profit: float = None
    stop_loss: float = None
    entry_time: datetime = None

class UpdateTradeRequest(BaseModel):
    exit_price: float = None
    exit_time: datetime = None
    pnl: float = None
    status: str = None
    take_profit: float = None
    stop_loss: float = None

class CloseTradeRequest(BaseModel):
    exit_price: float
    exit_time: datetime = None

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_trading_service(session: AsyncSession = Depends(get_db_session)) -> TradingService:
    return TradingService(session, redis_client.client if redis_client.client else None)

# Routes
@app.post("/trades")
async def create_trade(request: CreateTradeRequest, service: TradingService = Depends(get_trading_service)):
    """Create a new trade"""
    result = await service.create_trade(request.dict(exclude_unset=True))
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/trades/{trade_id}")
async def get_trade(trade_id: str, service: TradingService = Depends(get_trading_service)):
    """Get a trade by ID"""
    trade = await service.get_trade(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade

@app.put("/trades/{trade_id}")
async def update_trade(trade_id: str, request: UpdateTradeRequest, service: TradingService = Depends(get_trading_service)):
    """Update a trade"""
    result = await service.update_trade(trade_id, request.dict(exclude_unset=True))
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/trades/{trade_id}/close")
async def close_trade(trade_id: str, request: CloseTradeRequest, service: TradingService = Depends(get_trading_service)):
    """Close a trade"""
    result = await service.close_trade(trade_id, request.exit_price, request.exit_time)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/users/{user_id}/trades")
async def get_user_trades(
    user_id: str,
    symbol: str = None,
    status: str = None,
    trade_type: str = None,
    limit: int = 100,
    offset: int = 0,
    service: TradingService = Depends(get_trading_service)
):
    """Get trades for a user"""
    filters = {
        'symbol': symbol,
        'status': status,
        'trade_type': trade_type,
        'limit': limit,
        'offset': offset
    }
    filters = {k: v for k, v in filters.items() if v is not None}
    trades = await service.get_user_trades(user_id, filters)
    return {'trades': trades}

@app.get("/users/{user_id}/statistics")
async def get_statistics(
    user_id: str,
    period_days: int = 30,
    service: TradingService = Depends(get_trading_service)
):
    """Get trading statistics for a user"""
    stats = await service.get_trade_statistics(user_id, period_days)
    return stats

@app.get("/health")
async def health():
    """Health check"""
    db_healthy = await db.health_check()
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected"
    }

# Startup
@app.on_event("startup")
async def startup():
    await db.initialize()
    await redis_client.initialize()

@app.on_event("shutdown")
async def shutdown():
    await db.close()
    await redis_client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3003)

