import logging
from typing import Dict, List, Set, Any
from fastapi import WebSocket
import json

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # Store connections by user_id: {user_id: [WebSocket, ...]}
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Store channel subscriptions: {channel_name: {user_id, ...}}
        self.channel_subscriptions: Dict[str, Set[str]] = {
            "trades": set(),
            "signals": set(),
            "metrics": set(),
            "notifications": set()
        }

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected via WebSocket. Active sessions: {len(self.active_connections[user_id])}")

    def disconnect(self, user_id: str, websocket: WebSocket):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                # Also remove from all subscriptions
                for channel in self.channel_subscriptions:
                    if user_id in self.channel_subscriptions[channel]:
                        self.channel_subscriptions[channel].remove(user_id)
        logger.info(f"User {user_id} disconnected from WebSocket.")

    async def subscribe(self, user_id: str, channel: str):
        if channel in self.channel_subscriptions:
            self.channel_subscriptions[channel].add(user_id)
            logger.info(f"User {user_id} subscribed to channel: {channel}")
            return True
        return False

    async def unsubscribe(self, user_id: str, channel: str):
        if channel in self.channel_subscriptions and user_id in self.channel_subscriptions[channel]:
            self.channel_subscriptions[channel].remove(user_id)
            logger.info(f"User {user_id} unsubscribed from channel: {channel}")
            return True
        return False

    async def send_personal_message(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            # Create a copy of the list to iterate to avoid issues if connections are removed during iteration
            for connection in list(self.active_connections[user_id]):
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending message to user {user_id}: {e}")
                    self.active_connections[user_id].remove(connection)

    async def broadcast_to_channel(self, channel: str, message: dict):
        if channel in self.channel_subscriptions:
            subscribed_users = list(self.channel_subscriptions[channel])
            for user_id in subscribed_users:
                await self.send_personal_message(user_id, {
                    "channel": channel,
                    "type": "broadcast",
                    "payload": message
                })

manager = ConnectionManager()
