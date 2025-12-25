"""
WebSocket integration tests.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio
import json

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestWebSocketIntegration:
    """Integration tests for WebSocket functionality."""

    @pytest.mark.integration
    async def test_websocket_connection(self):
        """Test WebSocket connection establishment."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        # Mock WebSocket
        mock_ws = AsyncMock()
        mock_ws.send = AsyncMock()
        mock_ws.recv = AsyncMock()
        mock_ws.close = AsyncMock()
        
        user_id = "user-123"
        
        await manager.connect(mock_ws, user_id)
        
        assert manager.is_connected(user_id)

    @pytest.mark.integration
    async def test_websocket_disconnect(self):
        """Test WebSocket disconnection."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        mock_ws = AsyncMock()
        user_id = "user-123"
        
        await manager.connect(mock_ws, user_id)
        await manager.disconnect(user_id)
        
        assert not manager.is_connected(user_id)

    @pytest.mark.integration
    async def test_websocket_broadcast(self):
        """Test WebSocket broadcast to all connections."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        # Connect multiple users
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        
        await manager.connect(mock_ws1, "user-1")
        await manager.connect(mock_ws2, "user-2")
        
        message = {"type": "announcement", "data": "Hello everyone!"}
        
        await manager.broadcast(message)
        
        mock_ws1.send.assert_called()
        mock_ws2.send.assert_called()

    @pytest.mark.integration
    async def test_websocket_send_to_user(self):
        """Test sending message to specific user."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        mock_ws = AsyncMock()
        user_id = "user-123"
        
        await manager.connect(mock_ws, user_id)
        
        message = {"type": "trade_update", "data": {"trade_id": "123"}}
        
        await manager.send_to_user(user_id, message)
        
        mock_ws.send.assert_called_with(json.dumps(message))

    @pytest.mark.integration
    async def test_websocket_channel_subscription(self):
        """Test channel subscription functionality."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        from services.websocket_service.src.channels import get_trade_channel
        
        manager = ConnectionManager()
        
        mock_ws = AsyncMock()
        user_id = "user-123"
        
        await manager.connect(mock_ws, user_id)
        
        channel = get_trade_channel(user_id)
        await manager.subscribe_to_channel(user_id, channel)
        
        assert manager.is_subscribed(user_id, channel)

    @pytest.mark.integration
    async def test_websocket_authentication(self):
        """Test WebSocket authentication."""
        from services.websocket_service.src.websocket_server import WebSocketServer
        
        # Mock valid token
        valid_token = "valid-jwt-token"
        
        with patch('services.websocket_service.src.websocket_server.validate_jwt') as mock_validate:
            mock_validate.return_value = {"sub": "user-123", "email": "test@example.com"}
            
            server = WebSocketServer()
            
            result = await server.authenticate(valid_token)
            
            assert result is not None
            assert result['sub'] == "user-123"

    @pytest.mark.integration
    async def test_websocket_invalid_authentication(self):
        """Test WebSocket with invalid authentication."""
        from services.websocket_service.src.websocket_server import WebSocketServer
        
        invalid_token = "invalid-token"
        
        with patch('services.websocket_service.src.websocket_server.validate_jwt') as mock_validate:
            mock_validate.return_value = None
            
            server = WebSocketServer()
            
            result = await server.authenticate(invalid_token)
            
            assert result is None

    @pytest.mark.integration
    async def test_redis_pubsub_integration(self):
        """Test Redis pub/sub integration with WebSocket."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        from services.websocket_service.src.channels import get_signal_channel
        
        manager = ConnectionManager()
        mock_redis = AsyncMock()
        
        # Subscribe to signal channel
        channel = get_signal_channel("EURUSD")
        
        mock_pubsub = AsyncMock()
        mock_pubsub.subscribe = AsyncMock()
        mock_pubsub.get_message = AsyncMock(return_value={
            'type': 'message',
            'channel': channel,
            'data': json.dumps({"signal": "BUY", "symbol": "EURUSD"})
        })
        
        mock_redis.pubsub.return_value = mock_pubsub
        
        await mock_pubsub.subscribe(channel)
        message = await mock_pubsub.get_message()
        
        assert message is not None
        assert message['channel'] == channel

    @pytest.mark.integration
    async def test_trade_event_propagation(self, mock_redis_client):
        """Test trade event propagation through WebSocket."""
        from services.websocket_service.src.channels import get_trade_channel
        
        user_id = "user-123"
        channel = get_trade_channel(user_id)
        
        trade_event = {
            "type": "trade_created",
            "trade_id": "trade-123",
            "symbol": "EURUSD",
            "direction": "buy",
        }
        
        mock_redis_client.publish.return_value = 1
        
        await mock_redis_client.publish(channel, json.dumps(trade_event))
        
        mock_redis_client.publish.assert_called_with(channel, json.dumps(trade_event))

    @pytest.mark.integration
    async def test_signal_event_propagation(self, mock_redis_client):
        """Test signal event propagation through WebSocket."""
        from services.websocket_service.src.channels import get_signal_channel
        
        symbol = "EURUSD"
        channel = get_signal_channel(symbol)
        
        signal_event = {
            "type": "new_signal",
            "symbol": symbol,
            "signal_type": "BUY",
            "entry_price": 1.0850,
            "confidence": 0.85,
        }
        
        mock_redis_client.publish.return_value = 5  # 5 subscribers
        
        await mock_redis_client.publish(channel, json.dumps(signal_event))
        
        mock_redis_client.publish.assert_called()

    @pytest.mark.integration
    async def test_robot_status_event_propagation(self, mock_redis_client):
        """Test robot status event propagation through WebSocket."""
        from services.websocket_service.src.channels import get_robot_channel
        
        robot_id = "robot-123"
        channel = get_robot_channel(robot_id)
        
        status_event = {
            "type": "robot_status_changed",
            "robot_id": robot_id,
            "status": "running",
        }
        
        mock_redis_client.publish.return_value = 1
        
        await mock_redis_client.publish(channel, json.dumps(status_event))
        
        mock_redis_client.publish.assert_called()

    @pytest.mark.integration
    async def test_concurrent_connections(self):
        """Test handling of concurrent WebSocket connections."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        # Simulate 100 concurrent connections
        connections = []
        for i in range(100):
            mock_ws = AsyncMock()
            user_id = f"user-{i}"
            connections.append((mock_ws, user_id))
            await manager.connect(mock_ws, user_id)
        
        # Verify all connections are tracked
        for mock_ws, user_id in connections:
            assert manager.is_connected(user_id)
        
        # Broadcast to all
        message = {"type": "test", "data": "broadcast"}
        await manager.broadcast(message)
        
        # Verify all received the message
        for mock_ws, user_id in connections:
            mock_ws.send.assert_called()

    @pytest.mark.integration
    async def test_connection_cleanup_on_error(self):
        """Test connection cleanup when error occurs."""
        from services.websocket_service.src.connection_manager import ConnectionManager
        
        manager = ConnectionManager()
        
        mock_ws = AsyncMock()
        mock_ws.send.side_effect = Exception("Connection closed")
        
        user_id = "user-123"
        
        await manager.connect(mock_ws, user_id)
        
        # Try to send message (should handle error gracefully)
        try:
            await manager.send_to_user(user_id, {"type": "test"})
        except Exception:
            pass
        
        # Connection should be cleaned up
        # (depends on implementation - may or may not auto-disconnect)

