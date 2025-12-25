"""
Signal Service Main Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from signal_service import SignalService
from shared.database import db
from shared.redis_client import redis_client

load_dotenv()

app = FastAPI(
    title="Signal Service",
    version="1.0.0",
    description="Trading signals generation and distribution service for RobotTraderHub",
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
class GenerateSignalRequest(BaseModel):
    symbol: str
    timeframe: str
    price_data: dict  # Will be converted to DataFrame

class GetSignalsRequest(BaseModel):
    limit: int = 50
    active_only: bool = True

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_signal_service(session: AsyncSession = Depends(get_db_session)) -> SignalService:
    return SignalService(session, redis_client.client if redis_client.client else None)

# Routes
@app.post("/generate")
async def generate_signal(request: GenerateSignalRequest, service: SignalService = Depends(get_signal_service)):
    """Generate a trading signal"""
    try:
        # Convert price_data dict to DataFrame
        price_df = pd.DataFrame(request.price_data)
        
        signal = await service.generate_signal(
            request.symbol,
            request.timeframe,
            price_df
        )
        
        if not signal:
            raise HTTPException(status_code=400, detail="No signal generated")
        
        return signal
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/user/{user_id}")
async def get_user_signals(
    user_id: str,
    limit: int = 50,
    active_only: bool = True,
    service: SignalService = Depends(get_signal_service)
):
    """Get signals for a user"""
    signals = await service.get_user_signals(user_id, limit, active_only)
    return {'signals': signals}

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
    uvicorn.run(app, host="0.0.0.0", port=3005)

