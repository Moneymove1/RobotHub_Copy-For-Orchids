"""
WebSocket Service
Real-time notifications, trade updates, and live data streaming
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Set, Optional
import asyncio
import aioredis
import json
import os
import logging
from datetime import datetime
import jwt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

app = FastAPI(
    title="WebSocket Service",
    description="Real-time WebSocket service for notifications and live data",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    """Manages WebSocket connections and channels"""
    
    def __init__(self):
        # user_id -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # channel -> set of user_ids subscribed
        self.channel_subscriptions: Dict[str, Set[str]] = {}
        self.redis: Optional[aioredis.Redis] = None
        
    async def init_redis(self):
        """Initialize Redis connection"""
        self.redis = await aioredis.from_url(REDIS_URL)
        logger.info("Redis connection established")
        
    async def close_redis(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        logger.info(f"User {user_id} connected. Total connections: {len(self.active_connections[user_id])}")
        
        # Send welcome message
        await self.send_personal_message(user_id, {
            "type": "connected",
            "message": "Connected to RobotTraderHub",
            "timestamp": datetime.utcnow().isoformat()
        })
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove a WebSocket connection"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                # Unsubscribe from all channels
                for channel in list(self.channel_subscriptions.keys()):
                    self.channel_subscriptions[channel].discard(user_id)
        
        logger.info(f"User {user_id} disconnected")
    
    async def send_personal_message(self, user_id: str, message: dict):
        """Send a message to a specific user"""
        if user_id in self.active_connections:
            disconnected = set()
            for websocket in self.active_connections[user_id]:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to user {user_id}: {e}")
                    disconnected.add(websocket)
            
            # Clean up disconnected websockets
            for ws in disconnected:
                self.active_connections[user_id].discard(ws)
    
    async def broadcast_to_channel(self, channel: str, message: dict):
        """Broadcast a message to all users subscribed to a channel"""
        if channel in self.channel_subscriptions:
            for user_id in self.channel_subscriptions[channel]:
                await self.send_personal_message(user_id, message)
    
    async def broadcast_to_all(self, message: dict):
        """Broadcast a message to all connected users"""
        for user_id in self.active_connections:
            await self.send_personal_message(user_id, message)
    
    def subscribe_to_channel(self, user_id: str, channel: str):
        """Subscribe a user to a channel"""
        if channel not in self.channel_subscriptions:
            self.channel_subscriptions[channel] = set()
        self.channel_subscriptions[channel].add(user_id)
        logger.info(f"User {user_id} subscribed to {channel}")
    
    def unsubscribe_from_channel(self, user_id: str, channel: str):
        """Unsubscribe a user from a channel"""
        if channel in self.channel_subscriptions:
            self.channel_subscriptions[channel].discard(user_id)
            logger.info(f"User {user_id} unsubscribed from {channel}")
    
    def get_online_users(self) -> list:
        """Get list of online user IDs"""
        return list(self.active_connections.keys())
    
    def is_user_online(self, user_id: str) -> bool:
        """Check if a user is online"""
        return user_id in self.active_connections


manager = ConnectionManager()


def verify_token(token: str) -> Optional[dict]:
    """Verify JWT token and return user info"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "role": payload.get("role", "user")
        }
    except jwt.PyJWTError as e:
        logger.error(f"Token verification failed: {e}")
        return None


@app.on_event("startup")
async def startup():
    await manager.init_redis()
    # Start Redis subscriber for cross-service messaging
    asyncio.create_task(redis_subscriber())


@app.on_event("shutdown")
async def shutdown():
    await manager.close_redis()


async def redis_subscriber():
    """Subscribe to Redis channels for cross-service messaging"""
    try:
        pubsub = manager.redis.pubsub()
        await pubsub.psubscribe("notifications:*", "trades:*", "signals:*", "robot_status:*", "broadcast:*")
        
        logger.info("Redis pubsub subscribed")
        
        async for message in pubsub.listen():
            if message["type"] == "pmessage":
                channel = message["channel"].decode() if isinstance(message["channel"], bytes) else message["channel"]
                data = message["data"].decode() if isinstance(message["data"], bytes) else message["data"]
                
                try:
                    payload = json.loads(data)
                    
                    # Route message based on channel pattern
                    if channel.startswith("notifications:"):
                        user_id = channel.split(":")[1]
                        await manager.send_personal_message(user_id, {
                            "type": "notification",
                            **payload
                        })
                    
                    elif channel.startswith("trades:"):
                        user_id = channel.split(":")[1]
                        await manager.send_personal_message(user_id, {
                            "type": "trade_update",
                            **payload
                        })
                    
                    elif channel.startswith("signals:"):
                        # Broadcast to all users subscribed to signals channel
                        await manager.broadcast_to_channel("signals", {
                            "type": "new_signal",
                            **payload
                        })
                    
                    elif channel.startswith("robot_status:"):
                        user_id = channel.split(":")[1]
                        await manager.send_personal_message(user_id, {
                            "type": "robot_status",
                            **payload
                        })
                    
                    elif channel.startswith("broadcast:"):
                        await manager.broadcast_to_all({
                            "type": "broadcast",
                            **payload
                        })
                        
                except json.JSONDecodeError:
                    logger.error(f"Invalid JSON in Redis message: {data}")
                    
    except Exception as e:
        logger.error(f"Redis subscriber error: {e}")
        # Attempt to reconnect
        await asyncio.sleep(5)
        asyncio.create_task(redis_subscriber())


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...)
):
    """Main WebSocket endpoint"""
    # Verify token
    user = verify_token(token)
    if not user:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return
    
    user_id = user["id"]
    
    try:
        await manager.connect(websocket, user_id)
        
        # Auto-subscribe to personal channels
        manager.subscribe_to_channel(user_id, f"user:{user_id}")
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                data = await websocket.receive_json()
                await handle_client_message(user_id, data)
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error handling message from {user_id}: {e}")
                
    finally:
        manager.disconnect(websocket, user_id)


async def handle_client_message(user_id: str, data: dict):
    """Handle incoming WebSocket messages from clients"""
    msg_type = data.get("type")
    
    if msg_type == "ping":
        await manager.send_personal_message(user_id, {"type": "pong"})
    
    elif msg_type == "subscribe":
        channel = data.get("channel")
        if channel:
            # Validate channel access (implement based on entitlements)
            allowed_channels = ["signals", "market_data", "community"]
            if channel in allowed_channels or channel.startswith(f"user:{user_id}"):
                manager.subscribe_to_channel(user_id, channel)
                await manager.send_personal_message(user_id, {
                    "type": "subscribed",
                    "channel": channel
                })
    
    elif msg_type == "unsubscribe":
        channel = data.get("channel")
        if channel:
            manager.unsubscribe_from_channel(user_id, channel)
            await manager.send_personal_message(user_id, {
                "type": "unsubscribed",
                "channel": channel
            })
    
    elif msg_type == "heartbeat":
        # Client heartbeat - can be used for presence tracking
        await manager.send_personal_message(user_id, {
            "type": "heartbeat_ack",
            "timestamp": datetime.utcnow().isoformat()
        })


# HTTP endpoints for service-to-service communication
@app.post("/api/ws/send/{user_id}")
async def send_to_user(user_id: str, message: dict):
    """Send a message to a specific user (internal API)"""
    await manager.send_personal_message(user_id, message)
    return {"sent": True}


@app.post("/api/ws/broadcast/channel/{channel}")
async def broadcast_to_channel(channel: str, message: dict):
    """Broadcast to a channel (internal API)"""
    await manager.broadcast_to_channel(channel, message)
    return {"sent": True}


@app.post("/api/ws/broadcast/all")
async def broadcast_all(message: dict):
    """Broadcast to all users (internal API)"""
    await manager.broadcast_to_all(message)
    return {"sent": True}


@app.get("/api/ws/online-users")
async def get_online_users():
    """Get list of online users"""
    return {"online_users": manager.get_online_users()}


@app.get("/api/ws/is-online/{user_id}")
async def check_user_online(user_id: str):
    """Check if a user is online"""
    return {"online": manager.is_user_online(user_id)}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "websocket",
        "connections": len(manager.active_connections),
        "channels": len(manager.channel_subscriptions)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8020)
