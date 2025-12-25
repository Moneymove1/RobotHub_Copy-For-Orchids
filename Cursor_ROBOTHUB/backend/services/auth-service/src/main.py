"""
Auth Service Main Entry Point
"""
import os
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

import sys
from pathlib import Path
# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from auth_service import AuthService
from shared.database import db
from shared.redis_client import redis_client
from shared.prometheus_metrics import get_metrics, get_metrics_content_type
from shared.health_check import HealthChecker
from fastapi.responses import Response

load_dotenv()

app = FastAPI(
    title="Auth Service",
    version="1.0.0",
    description="Authentication and authorization service for RobotTraderHub",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Startup
@app.on_event("startup")
async def startup():
    await db.initialize()
    await redis_client.initialize()

# Health check
@app.get("/health")
async def health():
    """Health check endpoint"""
    health_checker = HealthChecker(db.get_session(), redis_client.client)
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

# Shutdown
@app.on_event("shutdown")
async def shutdown():
    await db.close()
    await redis_client.close()

# Request Models
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    first_name: str = None
    last_name: str = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Verify2FARequest(BaseModel):
    user_id: str
    token: str
    temp_token: str = None

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# Dependency
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_auth_service(session: AsyncSession = Depends(get_db_session)) -> AuthService:
    return AuthService(session, os.getenv("JWT_SECRET", "your-secret-key-change-in-production"))

# Routes
@app.post("/register")
async def register(request: RegisterRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Register a new user"""
    result = await auth_service.register_user(
        request.email,
        request.password,
        request.first_name,
        request.last_name
    )
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/login")
async def login(request: LoginRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Login user"""
    result = await auth_service.login(request.email, request.password)
    if not result.get('success'):
        raise HTTPException(status_code=401, detail=result.get('error'))
    return result

@app.post("/verify-2fa")
async def verify_2fa(request: Verify2FARequest, auth_service: AuthService = Depends(get_auth_service)):
    """Verify 2FA token"""
    result = await auth_service.verify_2fa(request.user_id, request.token, request.temp_token)
    if not result.get('success'):
        raise HTTPException(status_code=401, detail=result.get('error'))
    return result

@app.post("/setup-2fa")
async def setup_2fa(
    user_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Setup 2FA for user"""
    # Verify token
    payload = auth_service.verify_token(credentials.credentials)
    if not payload or payload.get('user_id') != user_id:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    result = await auth_service.setup_2fa(user_id)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/refresh")
async def refresh(request: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)):
    """Refresh access token"""
    result = await auth_service.refresh_access_token(request.refresh_token)
    if not result.get('success'):
        raise HTTPException(status_code=401, detail=result.get('error'))
    return result

@app.get("/health")
async def health():
    """Health check"""
    db_healthy = await db.health_check()
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3001)

