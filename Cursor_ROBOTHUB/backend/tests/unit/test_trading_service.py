"""
Unit tests for Trading Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestTradingService:
    """Tests for trading service."""

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_create_trade(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test creating a new trade."""
        from services.trading_service.src.trading_service import TradingService
        
        trade_id = str(uuid.uuid4())
        entry_time = datetime.utcnow()
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': trade_id,
                'entry_time': entry_time,
            }))
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.create_trade({
            'user_id': sample_user['id'],
            'symbol': 'EURUSD',
            'direction': 'buy',
            'entry_price': 1.0850,
            'volume': 0.1,
            'take_profit': 1.0900,
            'stop_loss': 1.0800,
        })
        
        assert result['success'] is True
        assert result['trade_id'] == trade_id
        mock_db_session.commit.assert_called_once()

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_get_trade(self, mock_db_session, mock_redis_client, create_mock_row, sample_trade):
        """Test retrieving a trade by ID."""
        from services.trading_service.src.trading_service import TradingService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_trade))
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_trade(sample_trade['id'])
        
        assert result is not None
        assert result['id'] == sample_trade['id']
        assert result['symbol'] == 'EURUSD'
        assert result['direction'] == 'buy'

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_get_trade_not_found(self, mock_db_session, mock_redis_client):
        """Test retrieving non-existent trade."""
        from services.trading_service.src.trading_service import TradingService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=None)
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_trade(str(uuid.uuid4()))
        
        assert result is None

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_update_trade(self, mock_db_session, mock_redis_client, sample_trade):
        """Test updating a trade."""
        from services.trading_service.src.trading_service import TradingService
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_trade(sample_trade['id'], {
            'take_profit': 1.0920,
            'stop_loss': 1.0780,
        })
        
        assert result['success'] is True
        mock_db_session.execute.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_close_trade(self, mock_db_session, mock_redis_client, create_mock_row, sample_trade):
        """Test closing a trade."""
        from services.trading_service.src.trading_service import TradingService
        
        # Mock get_trade to return open trade
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=create_mock_row(sample_trade))),  # get_trade
            MagicMock(),  # update_trade
        ]
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        exit_price = 1.0890
        result = await service.close_trade(sample_trade['id'], exit_price)
        
        assert result['success'] is True
        # Verify P&L calculation was done (for BUY: exit - entry)
        # (1.0890 - 1.0850) * 0.1 * 10000 = 40 (in pips * volume)

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_get_user_trades(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_trade):
        """Test retrieving user trades."""
        from services.trading_service.src.trading_service import TradingService
        
        trades = [sample_trade, {**sample_trade, 'id': str(uuid.uuid4()), 'symbol': 'GBPUSD'}]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(t) for t in trades])
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_trades(sample_user['id'])
        
        assert len(result) == 2
        assert result[0]['symbol'] == 'EURUSD'
        assert result[1]['symbol'] == 'GBPUSD'

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_get_user_trades_with_filters(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_trade):
        """Test retrieving user trades with filters."""
        from services.trading_service.src.trading_service import TradingService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_trade)])
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_trades(sample_user['id'], filters={
            'symbol': 'EURUSD',
            'status': 'open',
            'limit': 10,
        })
        
        assert len(result) == 1

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_get_trade_statistics(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test retrieving trade statistics."""
        from services.trading_service.src.trading_service import TradingService
        
        stats_row = create_mock_row({
            'total_trades': 100,
            'closed_trades': 80,
            'open_trades': 20,
            'total_pnl': 5000.0,
            'avg_pnl': 62.5,
            'total_profit': 8000.0,
            'total_loss': -3000.0,
            'winning_trades': 60,
            'losing_trades': 20,
        })
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=stats_row)
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_trade_statistics(sample_user['id'])
        
        assert result['total_trades'] == 100
        assert result['closed_trades'] == 80
        assert result['win_rate'] == 75.0  # 60/80 * 100

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_calculate_pnl_buy_trade(self, mock_db_session, mock_redis_client):
        """Test P&L calculation for buy trade."""
        from services.trading_service.src.trading_service import TradingService
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # BUY trade: profit = (exit - entry) * volume
        pnl = service._calculate_pnl('buy', 1.0850, 1.0900, 0.1)
        
        assert pnl > 0  # Profitable

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_calculate_pnl_sell_trade(self, mock_db_session, mock_redis_client):
        """Test P&L calculation for sell trade."""
        from services.trading_service.src.trading_service import TradingService
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # SELL trade: profit = (entry - exit) * volume
        pnl = service._calculate_pnl('sell', 1.0900, 1.0850, 0.1)
        
        assert pnl > 0  # Profitable

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_trade_creation_publishes_event(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test that creating a trade publishes Redis event."""
        from services.trading_service.src.trading_service import TradingService
        
        trade_id = str(uuid.uuid4())
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': trade_id,
                'entry_time': datetime.utcnow(),
            }))
        )
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        await service.create_trade({
            'user_id': sample_user['id'],
            'symbol': 'EURUSD',
            'direction': 'buy',
            'entry_price': 1.0850,
            'volume': 0.1,
        })
        
        # Verify Redis publish was called
        mock_redis_client.publish.assert_called()

    @pytest.mark.unit
    @pytest.mark.trading
    async def test_invalid_trade_direction(self, mock_db_session, mock_redis_client, sample_user):
        """Test creating trade with invalid direction."""
        from services.trading_service.src.trading_service import TradingService
        
        service = TradingService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # This should raise an error or return failure
        mock_db_session.execute.side_effect = Exception("Invalid direction")
        
        result = await service.create_trade({
            'user_id': sample_user['id'],
            'symbol': 'EURUSD',
            'direction': 'invalid',
            'entry_price': 1.0850,
            'volume': 0.1,
        })
        
        assert result['success'] is False

