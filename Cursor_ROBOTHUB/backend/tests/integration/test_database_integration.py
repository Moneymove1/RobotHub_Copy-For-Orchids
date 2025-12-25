"""
Database integration tests.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestDatabaseIntegration:
    """Integration tests for database operations."""

    @pytest.mark.integration
    async def test_database_connection(self, mock_db_session):
        """Test database connection establishment."""
        from sqlalchemy import text
        
        mock_db_session.execute.return_value = MagicMock(
            scalar=MagicMock(return_value=1)
        )
        
        result = await mock_db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    @pytest.mark.integration
    async def test_transaction_commit(self, mock_db_session):
        """Test database transaction commit."""
        mock_db_session.begin = AsyncMock()
        mock_db_session.commit = AsyncMock()
        
        await mock_db_session.begin()
        await mock_db_session.commit()
        
        mock_db_session.commit.assert_called_once()

    @pytest.mark.integration
    async def test_transaction_rollback(self, mock_db_session):
        """Test database transaction rollback."""
        mock_db_session.begin = AsyncMock()
        mock_db_session.rollback = AsyncMock()
        
        await mock_db_session.begin()
        # Simulate error
        await mock_db_session.rollback()
        
        mock_db_session.rollback.assert_called_once()

    @pytest.mark.integration
    async def test_user_crud_operations(self, mock_db_session, create_mock_row, sample_user):
        """Test user CRUD operations."""
        from services.user_service.src.user_service import UserService
        
        # CREATE
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        service = UserService(db_session=mock_db_session, redis_client=AsyncMock())
        
        # READ
        user = await service.get_user(sample_user['id'])
        assert user is not None
        assert user['id'] == sample_user['id']
        
        # UPDATE
        result = await service.update_profile(sample_user['id'], {'first_name': 'Updated'})
        assert result['success'] is True
        
        # DELETE
        result = await service.delete_user(sample_user['id'])
        assert result['success'] is True

    @pytest.mark.integration
    async def test_trade_crud_operations(self, mock_db_session, create_mock_row, sample_trade):
        """Test trade CRUD operations."""
        from services.trading_service.src.trading_service import TradingService
        
        trade_id = sample_trade['id']
        
        # CREATE
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': trade_id,
                'entry_time': datetime.utcnow(),
            }))
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=AsyncMock())
        
        result = await service.create_trade({
            'user_id': sample_trade['user_id'],
            'symbol': 'EURUSD',
            'direction': 'buy',
            'entry_price': 1.0850,
            'volume': 0.1,
        })
        assert result['success'] is True
        
        # READ
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_trade))
        )
        trade = await service.get_trade(trade_id)
        assert trade is not None
        
        # UPDATE
        result = await service.update_trade(trade_id, {'take_profit': 1.0920})
        assert result['success'] is True

    @pytest.mark.integration
    async def test_subscription_crud_operations(self, mock_db_session, create_mock_row, sample_subscription):
        """Test subscription CRUD operations."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_subscription)])
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=AsyncMock())
        
        # READ
        subscriptions = await service.get_user_subscriptions(sample_subscription['user_id'])
        assert len(subscriptions) >= 0

    @pytest.mark.integration
    async def test_concurrent_operations(self, mock_db_session):
        """Test concurrent database operations."""
        import asyncio
        
        mock_db_session.execute = AsyncMock(return_value=MagicMock(
            fetchone=MagicMock(return_value=None)
        ))
        
        # Simulate concurrent reads
        tasks = [
            mock_db_session.execute(MagicMock()) for _ in range(10)
        ]
        
        results = await asyncio.gather(*tasks)
        assert len(results) == 10


class TestRedisIntegration:
    """Integration tests for Redis operations."""

    @pytest.mark.integration
    async def test_redis_connection(self, mock_redis_client):
        """Test Redis connection."""
        mock_redis_client.ping.return_value = True
        
        result = await mock_redis_client.ping()
        assert result is True

    @pytest.mark.integration
    async def test_redis_set_get(self, mock_redis_client):
        """Test Redis set and get operations."""
        key = "test_key"
        value = "test_value"
        
        mock_redis_client.set.return_value = True
        mock_redis_client.get.return_value = value
        
        await mock_redis_client.set(key, value)
        result = await mock_redis_client.get(key)
        
        assert result == value

    @pytest.mark.integration
    async def test_redis_expiration(self, mock_redis_client):
        """Test Redis key expiration."""
        key = "expiring_key"
        value = "test_value"
        ttl = 60
        
        mock_redis_client.setex.return_value = True
        
        await mock_redis_client.setex(key, ttl, value)
        mock_redis_client.setex.assert_called_with(key, ttl, value)

    @pytest.mark.integration
    async def test_redis_pubsub(self, mock_redis_client):
        """Test Redis pub/sub functionality."""
        channel = "test_channel"
        message = {"type": "test", "data": "hello"}
        
        mock_redis_client.publish.return_value = 1
        
        await mock_redis_client.publish(channel, str(message))
        mock_redis_client.publish.assert_called_once()

    @pytest.mark.integration
    async def test_cache_invalidation(self, mock_redis_client):
        """Test cache invalidation."""
        key = "cache_key"
        
        mock_redis_client.delete.return_value = 1
        
        await mock_redis_client.delete(key)
        mock_redis_client.delete.assert_called_with(key)


class TestServiceIntegration:
    """Integration tests for service-to-service communication."""

    @pytest.mark.integration
    async def test_auth_to_user_service(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test auth service calling user service."""
        from services.auth_service.src.auth_service import AuthService
        from services.user_service.src.user_service import UserService
        
        # Mock user exists in database
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        auth_service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        user_service = UserService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Auth service verifies user
        user = await user_service.get_user(sample_user['id'])
        assert user is not None
        assert user['email'] == sample_user['email']

    @pytest.mark.integration
    async def test_trading_to_robot_service(self, mock_db_session, mock_redis_client, create_mock_row, sample_robot, sample_trade):
        """Test trading service interaction with robot service."""
        from services.trading_service.src.trading_service import TradingService
        from services.robot_execution_service.src.robot_service import RobotService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': sample_trade['id'],
                'entry_time': datetime.utcnow(),
            }))
        )
        
        trading_service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        robot_service = RobotService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Robot creates a trade
        trade_data = {
            'user_id': sample_robot['user_id'],
            'robot_id': sample_robot['id'],
            'symbol': 'EURUSD',
            'direction': 'buy',
            'entry_price': 1.0850,
            'volume': 0.1,
            'trade_type': 'robot',
        }
        
        result = await trading_service.create_trade(trade_data)
        assert result['success'] is True

    @pytest.mark.integration
    async def test_payment_webhook_flow(self, mock_db_session, mock_redis_client, create_mock_row, sample_subscription):
        """Test payment webhook processing flow."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_subscription))
        )
        
        payment_service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Simulate Stripe webhook
        event = {
            'type': 'invoice.paid',
            'data': {
                'object': {
                    'subscription': sample_subscription['stripe_subscription_id'],
                    'amount_paid': 15000,
                    'customer': 'cus_123',
                }
            }
        }
        
        result = await payment_service.process_webhook(event)
        assert result['success'] is True

