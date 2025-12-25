"""
WebSocket Server
Handles WebSocket connections and message routing
"""
import asyncio
import json
import logging
import jwt
import os
from typing import Optional
from websockets.server import WebSocketServerProtocol, serve
from websockets.exceptions import ConnectionClosed

from connection_manager import ConnectionManager
from channels import (
    get_trade_channel,
    get_signal_channel,
    get_robot_status_channel,
    get_notification_channel,
    get_user_channel,
    ALL_CHANNELS
)

logger = logging.getLogger(__name__)

class WebSocketServer:
    """WebSocket server for real-time updates"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self.connection_manager = ConnectionManager()
        self.jwt_secret = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
    
    def authenticate(self, token: str) -> Optional[str]:
        """Authenticate JWT token and return user_id"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=["HS256"])
            return payload.get("user_id") or payload.get("sub")
        except jwt.ExpiredSignatureError:
            logger.warning("Expired JWT token")
            return None
        except jwt.InvalidTokenError:
            logger.warning("Invalid JWT token")
            return None
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return None
    
    async def handle_connection(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a new WebSocket connection"""
        user_id = None
        
        try:
            # Wait for authentication message
            auth_message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
            auth_data = json.loads(auth_message)
            
            token = auth_data.get("token")
            if not token:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "Authentication token required"
                }))
                await websocket.close()
                return
            
            # Authenticate user
            user_id = self.authenticate(token)
            if not user_id:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "Authentication failed"
                }))
                await websocket.close()
                return
            
            # Connect user
            await self.connection_manager.connect(websocket, user_id)
            
            # Send welcome message
            await websocket.send(json.dumps({
                "type": "connected",
                "user_id": user_id,
                "message": "WebSocket connection established"
            }))
            
            # Handle incoming messages
            async for message in websocket:
                try:
                    await self.handle_message(user_id, json.loads(message))
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "Invalid JSON format"
                    }))
                except Exception as e:
                    logger.error(f"Error handling message from {user_id}: {e}")
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "Error processing message"
                    }))
        
        except asyncio.TimeoutError:
            logger.warning("Connection timeout waiting for authentication")
            await websocket.close()
        except ConnectionClosed:
            logger.info(f"Connection closed for user {user_id}")
        except Exception as e:
            logger.error(f"Connection error: {e}")
        finally:
            if user_id:
                await self.connection_manager.disconnect(user_id)
    
    async def handle_message(self, user_id: str, message: dict):
        """Handle incoming message from client"""
        message_type = message.get("type")
        
        if message_type == "subscribe":
            channels = message.get("channels", [])
            for channel in channels:
                await self.connection_manager.subscribe(user_id, channel)
            # Send confirmation
            await self.connection_manager.send_to_user(user_id, {
                "type": "subscribed",
                "channels": channels
            })
        
        elif message_type == "unsubscribe":
            channels = message.get("channels", [])
            for channel in channels:
                await self.connection_manager.unsubscribe(user_id, channel)
            # Send confirmation
            await self.connection_manager.send_to_user(user_id, {
                "type": "unsubscribed",
                "channels": channels
            })
        
        elif message_type == "ping":
            await self.connection_manager.send_to_user(user_id, {
                "type": "pong"
            })
        
        else:
            logger.warning(f"Unknown message type: {message_type}")
    
    async def start(self):
        """Start the WebSocket server"""
        logger.info(f"Starting WebSocket server on {self.host}:{self.port}")
        async with serve(self.handle_connection, self.host, self.port):
            await asyncio.Future()  # Run forever
    
    def get_connection_manager(self) -> ConnectionManager:
        """Get the connection manager instance"""
        return self.connection_manager

