"""
User Service Main Entry Point
"""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from user_service import UserService
from shared.database import db
from shared.redis_client import redis_client
from shared.prometheus_metrics import get_metrics, get_metrics_content_type
from shared.health_check import HealthChecker
from admin_routes import router as admin_router
from fastapi.responses import Response

load_dotenv()

app = FastAPI(
    title="User Service",
    version="1.0.0",
    description="User management service for RobotTraderHub",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Include admin routes
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class UpdateUserRequest(BaseModel):
    first_name: str = None
    last_name: str = None
    phone: str = None
    country_code: str = None

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_user_service(session: AsyncSession = Depends(get_db_session)) -> UserService:
    return UserService(session, redis_client.client if redis_client.client else None)

# Routes
@app.get("/users/{user_id}")
async def get_user(user_id: str, service: UserService = Depends(get_user_service)):
    """Get user by ID"""
    user = await service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.put("/users/{user_id}")
async def update_user(user_id: str, request: UpdateUserRequest, service: UserService = Depends(get_user_service)):
    """Update user"""
    result = await service.update_user(user_id, request.dict(exclude_unset=True))
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.get("/users/{user_id}/profile")
async def get_profile(user_id: str, service: UserService = Depends(get_user_service)):
    """Get user profile"""
    profile = await service.get_user_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@app.get("/users/{user_id}/preferences")
async def get_preferences(user_id: str, service: UserService = Depends(get_user_service)):
    """Get user preferences"""
    prefs = await service.get_user_preferences(user_id)
    return prefs or {}

@app.get("/health")
async def health():
    """Health check endpoint"""
    health_checker = HealthChecker(db.get_session())
    health_status = await health_checker.get_comprehensive_health()
    status_code = 200 if health_status['overall_status'] == 'healthy' else 503
    return Response(
        content=str(health_status),
        status_code=status_code,
        media_type="application/json"
    )

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(
        content=get_metrics(),
        media_type=get_metrics_content_type()
    )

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
    uvicorn.run(app, host="0.0.0.0", port=3002)

