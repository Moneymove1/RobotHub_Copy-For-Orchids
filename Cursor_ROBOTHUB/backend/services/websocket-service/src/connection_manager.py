"""
WebSocket Connection Manager
Manages active WebSocket connections and subscriptions
"""
import asyncio
import json
import logging
from typing import Dict, Set, Optional
from websockets.server import WebSocketServerProtocol
import jwt
import os

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections and channel subscriptions"""
    
    def __init__(self):
        # Map of user_id -> WebSocket connection
        self.connections: Dict[str, WebSocketServerProtocol] = {}
        # Map of channel -> Set of user_ids subscribed
        self.channel_subscriptions: Dict[str, Set[str]] = {}
        # Map of user_id -> Set of channels subscribed
        self.user_channels: Dict[str, Set[str]] = {}
    
    async def connect(self, websocket: WebSocketServerProtocol, user_id: str) -> bool:
        """Add a new connection"""
        try:
            # Close existing connection if any
            if user_id in self.connections:
                await self.disconnect(user_id)
            
            self.connections[user_id] = websocket
            logger.info(f"User {user_id} connected to WebSocket")
            return True
        except Exception as e:
            logger.error(f"Error connecting user {user_id}: {e}")
            return False
    
    async def disconnect(self, user_id: str):
        """Remove a connection and unsubscribe from all channels"""
        if user_id in self.connections:
            # Unsubscribe from all channels
            if user_id in self.user_channels:
                channels = self.user_channels[user_id].copy()
                for channel in channels:
                    await self.unsubscribe(user_id, channel)
            
            del self.connections[user_id]
            if user_id in self.user_channels:
                del self.user_channels[user_id]
            
            logger.info(f"User {user_id} disconnected from WebSocket")
    
    async def subscribe(self, user_id: str, channel: str) -> bool:
        """Subscribe a user to a channel"""
        if user_id not in self.connections:
            logger.warning(f"User {user_id} not connected, cannot subscribe to {channel}")
            return False
        
        if channel not in self.channel_subscriptions:
            self.channel_subscriptions[channel] = set()
        
        self.channel_subscriptions[channel].add(user_id)
        
        if user_id not in self.user_channels:
            self.user_channels[user_id] = set()
        self.user_channels[user_id].add(channel)
        
        logger.info(f"User {user_id} subscribed to channel {channel}")
        return True
    
    async def unsubscribe(self, user_id: str, channel: str) -> bool:
        """Unsubscribe a user from a channel"""
        if channel in self.channel_subscriptions and user_id in self.channel_subscriptions[channel]:
            self.channel_subscriptions[channel].remove(user_id)
            if not self.channel_subscriptions[channel]:
                del self.channel_subscriptions[channel]
        
        if user_id in self.user_channels and channel in self.user_channels[user_id]:
            self.user_channels[user_id].remove(channel)
            if not self.user_channels[user_id]:
                del self.user_channels[user_id]
        
        logger.info(f"User {user_id} unsubscribed from channel {channel}")
        return True
    
    async def send_to_user(self, user_id: str, message: dict) -> bool:
        """Send a message to a specific user"""
        if user_id not in self.connections:
            return False
        
        try:
            websocket = self.connections[user_id]
            await websocket.send(json.dumps(message))
            return True
        except Exception as e:
            logger.error(f"Error sending message to user {user_id}: {e}")
            await self.disconnect(user_id)
            return False
    
    async def broadcast_to_channel(self, channel: str, message: dict) -> int:
        """Broadcast a message to all users subscribed to a channel"""
        if channel not in self.channel_subscriptions:
            return 0
        
        sent_count = 0
        disconnected_users = []
        
        for user_id in self.channel_subscriptions[channel].copy():
            if await self.send_to_user(user_id, message):
                sent_count += 1
            else:
                disconnected_users.append(user_id)
        
        # Clean up disconnected users
        for user_id in disconnected_users:
            if user_id in self.channel_subscriptions[channel]:
                self.channel_subscriptions[channel].remove(user_id)
        
        return sent_count
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return len(self.connections)
    
    def get_channel_subscriber_count(self, channel: str) -> int:
        """Get number of subscribers to a channel"""
        return len(self.channel_subscriptions.get(channel, set()))

