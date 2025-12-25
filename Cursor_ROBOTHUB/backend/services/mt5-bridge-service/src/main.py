"""
MT5 Bridge Service Main Entry Point
"""
import os
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from mt5_bridge import MT5Bridge
from shared.database import db
from shared.encryption import EncryptionService

load_dotenv()

app = FastAPI(title="MT5 Bridge Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class ConnectRequest(BaseModel):
    user_id: str
    account_id: str

class TradeRequest(BaseModel):
    symbol: str
    type: int  # ORDER_TYPE_BUY or ORDER_TYPE_SELL
    volume: float
    sl: float = None
    tp: float = None
    deviation: int = 10
    magic: int = 234000
    comment: str = ""

class ClosePositionRequest(BaseModel):
    ticket: int

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_mt5_bridge(session: AsyncSession = Depends(get_db_session)) -> MT5Bridge:
    encryption = EncryptionService()
    return MT5Bridge(session, encryption)

# Routes
@app.post("/connect")
async def connect(request: ConnectRequest, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Connect to MT5 account"""
    result = await bridge.connect_account(request.user_id, request.account_id)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/disconnect/{connection_id}")
async def disconnect(connection_id: str, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Disconnect from MT5 account"""
    result = await bridge.disconnect_account(connection_id)
    return result

@app.post("/trade/{connection_id}")
async def execute_trade(connection_id: str, request: TradeRequest, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Execute a trade"""
    trade_request = request.dict()
    result = await bridge.execute_trade(connection_id, trade_request)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/positions/{connection_id}")
async def get_positions(connection_id: str, symbol: str = None, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Get open positions"""
    positions = await bridge.get_positions(connection_id, symbol)
    return {'positions': positions}

@app.post("/close-position/{connection_id}")
async def close_position(connection_id: str, request: ClosePositionRequest, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Close a position"""
    result = await bridge.close_position(connection_id, request.ticket)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/account-info/{connection_id}")
async def get_account_info(connection_id: str, bridge: MT5Bridge = Depends(get_mt5_bridge)):
    """Get account information"""
    info = await bridge.get_account_info(connection_id)
    if not info:
        raise HTTPException(status_code=404, detail="Account info not available")
    return info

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

@app.on_event("shutdown")
async def shutdown():
    await db.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3002)

