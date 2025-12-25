"""
RobotTraderHub - Main FastAPI Application
Complete backend with all services
"""
from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import time
import json
import asyncio

from app.core.config import settings
from app.core.database import init_db, close_db, get_db
from app.core.redis import init_redis, close_redis
from app.core.security import decode_token
from app.api.v1 import api_router
from app.middleware.rate_limiter import RateLimiterMiddleware
from app.middleware.request_logger import RequestLoggerMiddleware
from app.core.websocket import manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting RobotTraderHub API...")
    await init_db()
    await init_redis()
    logger.info("Database and Redis initialized")
    
    # Start News Service
    from app.services.news_service import news_service
    asyncio.create_task(news_service.start_updater())
    
    yield
    
    # Shutdown
    logger.info("Shutting down RobotTraderHub API...")
    await close_db()
    await close_redis()
    logger.info("Cleanup complete")


# Create FastAPI app
app = FastAPI(
    title="RobotTraderHub API",
    description="Complete API for automated trading platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Middleware
app.add_middleware(RequestLoggerMiddleware)
app.add_middleware(RateLimiterMiddleware)


# Exception Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code,
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "status_code": 500,
        }
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0"
    }


# Include API router
app.include_router(api_router, prefix="/api")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = None):
    """
    WebSocket endpoint for real-time updates.
    Expects JWT token in query parameters for authentication.
    """
    user_id = "anonymous"
    if token:
        try:
            # Validate token and get user_id
            payload = decode_token(token)
            if payload and payload.get("sub"):
                user_id = str(payload.get("sub"))
            else:
                logger.error("WebSocket auth failed: Invalid token payload")
                await websocket.close(code=4001)
                return
        except Exception as e:
            logger.error(f"WebSocket auth failed: {e}")
            await websocket.close(code=4001)
            return

    await manager.connect(user_id, websocket)

    try:
        while True:
            # Receive data from client
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                msg_type = message.get("type")
                payload = message.get("payload", {})

                if msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
                
                elif msg_type == "subscribe":
                    channel = payload.get("channel")
                    if channel:
                        await manager.subscribe(user_id, channel)
                        await websocket.send_json({
                            "type": "subscribed",
                            "payload": {"channel": channel}
                        })

                elif msg_type == "unsubscribe":
                    channel = payload.get("channel")
                    if channel:
                        await manager.unsubscribe(user_id, channel)
                        await websocket.send_json({
                            "type": "unsubscribed",
                            "payload": {"channel": channel}
                        })

            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON received from user {user_id}")

    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        manager.disconnect(user_id, websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

