"""
WebSocket Connection Manager
"""
from fastapi import WebSocket
from typing import Dict, Set, Any, Optional
import json
import logging
import asyncio

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manage WebSocket connections"""
    
    def __init__(self):
        # user_id -> set of connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # room_id -> set of user_ids
        self.rooms: Dict[str, Set[str]] = {}
        self.lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """Accept and register connection"""
        await websocket.accept()
        
        async with self.lock:
            if user_id not in self.active_connections:
                self.active_connections[user_id] = set()
            self.active_connections[user_id].add(websocket)
        
        logger.info(f"WebSocket connected: {user_id}")
    
    async def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove connection"""
        async with self.lock:
            if user_id in self.active_connections:
                self.active_connections[user_id].discard(websocket)
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]
        
        logger.info(f"WebSocket disconnected: {user_id}")
    
    async def send_personal(self, user_id: str, message: Dict[str, Any]):
        """Send message to specific user"""
        if user_id in self.active_connections:
            data = json.dumps(message)
            disconnected = set()
            
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_text(data)
                except Exception as e:
                    logger.error(f"Failed to send to {user_id}: {e}")
                    disconnected.add(connection)
            
            # Clean up disconnected
            for conn in disconnected:
                self.active_connections[user_id].discard(conn)
    
    async def broadcast(self, message: Dict[str, Any], exclude: Optional[Set[str]] = None):
        """Broadcast to all connected users"""
        exclude = exclude or set()
        data = json.dumps(message)
        
        for user_id, connections in self.active_connections.items():
            if user_id in exclude:
                continue
            
            for connection in connections:
                try:
                    await connection.send_text(data)
                except Exception:
                    pass
    
    async def join_room(self, user_id: str, room_id: str):
        """Join a room"""
        async with self.lock:
            if room_id not in self.rooms:
                self.rooms[room_id] = set()
            self.rooms[room_id].add(user_id)
    
    async def leave_room(self, user_id: str, room_id: str):
        """Leave a room"""
        async with self.lock:
            if room_id in self.rooms:
                self.rooms[room_id].discard(user_id)
                if not self.rooms[room_id]:
                    del self.rooms[room_id]
    
    async def send_to_room(self, room_id: str, message: Dict[str, Any], exclude: Optional[Set[str]] = None):
        """Send message to all users in room"""
        exclude = exclude or set()
        
        if room_id in self.rooms:
            for user_id in self.rooms[room_id]:
                if user_id not in exclude:
                    await self.send_personal(user_id, message)
    
    def get_online_users(self) -> Set[str]:
        """Get all online user IDs"""
        return set(self.active_connections.keys())
    
    def is_online(self, user_id: str) -> bool:
        """Check if user is online"""
        return user_id in self.active_connections


# Global connection manager
connection_manager = ConnectionManager()

