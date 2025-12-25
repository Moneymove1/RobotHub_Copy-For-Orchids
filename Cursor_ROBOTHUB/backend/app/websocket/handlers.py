"""
WebSocket Handlers
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
import json
import logging

from app.websocket.manager import connection_manager
from app.core.security import decode_token

logger = logging.getLogger(__name__)

websocket_router = APIRouter()


async def get_user_from_token(token: str) -> str | None:
    """Extract user ID from JWT token"""
    payload = decode_token(token)
    if payload:
        return payload.get("sub")
    return None


@websocket_router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...)
):
    """Main WebSocket endpoint"""
    # Authenticate
    user_id = await get_user_from_token(token)
    if not user_id:
        await websocket.close(code=4001, reason="Invalid token")
        return
    
    # Connect
    await connection_manager.connect(websocket, user_id)
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle message types
            await handle_message(user_id, message)
            
    except WebSocketDisconnect:
        await connection_manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for {user_id}: {e}")
        await connection_manager.disconnect(websocket, user_id)


async def handle_message(user_id: str, message: dict):
    """Handle incoming WebSocket message"""
    msg_type = message.get("type")
    payload = message.get("payload", {})
    
    if msg_type == "ping":
        await connection_manager.send_personal(user_id, {"type": "pong"})
    
    elif msg_type == "subscribe":
        channel = payload.get("channel")
        if channel:
            await connection_manager.join_room(user_id, channel)
            await connection_manager.send_personal(user_id, {
                "type": "subscribed",
                "channel": channel
            })
    
    elif msg_type == "unsubscribe":
        channel = payload.get("channel")
        if channel:
            await connection_manager.leave_room(user_id, channel)
            await connection_manager.send_personal(user_id, {
                "type": "unsubscribed",
                "channel": channel
            })
    
    elif msg_type == "chat":
        # Handle chat message
        room_id = payload.get("room")
        content = payload.get("content")
        if room_id and content:
            await connection_manager.send_to_room(room_id, {
                "type": "chat",
                "payload": {
                    "from": user_id,
                    "content": content,
                    "room": room_id
                }
            })
    
    else:
        logger.warning(f"Unknown message type: {msg_type}")


# Helper functions for external use
async def notify_user(user_id: str, notification_type: str, data: dict):
    """Send notification to user via WebSocket"""
    await connection_manager.send_personal(user_id, {
        "type": "notification",
        "payload": {
            "notificationType": notification_type,
            **data
        }
    })


async def notify_trade_update(user_id: str, trade_data: dict):
    """Notify user of trade update"""
    await connection_manager.send_personal(user_id, {
        "type": "trade_update",
        "payload": trade_data
    })


async def notify_signal(user_id: str, signal_data: dict):
    """Notify user of new signal"""
    await connection_manager.send_personal(user_id, {
        "type": "signal",
        "payload": signal_data
    })


async def broadcast_announcement(announcement: dict):
    """Broadcast announcement to all users"""
    await connection_manager.broadcast({
        "type": "announcement",
        "payload": announcement
    })

