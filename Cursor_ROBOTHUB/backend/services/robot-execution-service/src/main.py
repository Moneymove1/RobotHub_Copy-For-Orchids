"""
Main entry point for Robot Execution Service
"""
import asyncio
import os
from dotenv import load_dotenv
import docker
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from robot_execution_service import RobotExecutionService
from shared.database import db
from shared.redis_client import redis_client

load_dotenv()

app = FastAPI(title="Robot Execution Service", version="1.0.0")

# Include admin routes
from admin_routes import router as admin_router
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class StartRobotRequest(BaseModel):
    robot_id: str
    user_id: str
    config: dict = {}

# Dependencies
async def get_db_session() -> AsyncSession:
    async with db.get_session() as session:
        yield session

async def get_service(session: AsyncSession = Depends(get_db_session)) -> RobotExecutionService:
    docker_client = docker.from_env()
    return RobotExecutionService(session, redis_client.client, docker_client)

# Routes
@app.post("/robots/{robot_id}/start")
async def start_robot(robot_id: str, request: StartRobotRequest, service: RobotExecutionService = Depends(get_service)):
    """Start a robot"""
    result = await service.start_robot(robot_id, request.user_id, request.config)
    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))
    return result

@app.post("/robots/{robot_id}/stop")
async def stop_robot(robot_id: str, service: RobotExecutionService = Depends(get_service)):
    """Stop a robot"""
    result = await service.stop_robot(robot_id)
    return result

@app.post("/robots/{robot_id}/pause")
async def pause_robot(robot_id: str, service: RobotExecutionService = Depends(get_service)):
    """Pause a robot"""
    result = await service.pause_robot(robot_id)
    return result

@app.post("/robots/{robot_id}/resume")
async def resume_robot(robot_id: str, service: RobotExecutionService = Depends(get_service)):
    """Resume a robot"""
    result = await service.resume_robot(robot_id)
    return result

@app.get("/robots/{robot_id}/status")
async def get_robot_status(robot_id: str, service: RobotExecutionService = Depends(get_service)):
    """Get robot status"""
    status = await service.get_robot_status(robot_id)
    return status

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
    uvicorn.run(app, host="0.0.0.0", port=3004)
