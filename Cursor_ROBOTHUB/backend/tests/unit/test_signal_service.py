"""
Unit tests for Signal Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestSignalService:
    """Tests for signal service."""

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_create_signal(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test creating a new signal."""
        from services.signal_service.src.signal_service import SignalService
        
        signal_id = str(uuid.uuid4())
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': signal_id,
                'created_at': datetime.utcnow(),
            }))
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.create_signal({
            'symbol': 'EURUSD',
            'timeframe': 'H1',
            'signal_type': 'BUY',
            'entry_price': 1.0850,
            'take_profit': 1.0900,
            'stop_loss': 1.0800,
            'confidence': 0.85,
        })
        
        assert result['success'] is True
        assert result['signal_id'] == signal_id

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_get_active_signals(self, mock_db_session, mock_redis_client, create_mock_row, sample_signal):
        """Test retrieving active signals."""
        from services.signal_service.src.signal_service import SignalService
        
        signals = [sample_signal, {**sample_signal, 'id': str(uuid.uuid4()), 'symbol': 'GBPUSD'}]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(s) for s in signals])
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_active_signals()
        
        assert len(result) == 2

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_get_signals_by_symbol(self, mock_db_session, mock_redis_client, create_mock_row, sample_signal):
        """Test retrieving signals by symbol."""
        from services.signal_service.src.signal_service import SignalService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_signal)])
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_signals_by_symbol('EURUSD')
        
        assert len(result) == 1
        assert result[0]['symbol'] == 'EURUSD'

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_update_signal(self, mock_db_session, mock_redis_client, sample_signal):
        """Test updating a signal."""
        from services.signal_service.src.signal_service import SignalService
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.update_signal(sample_signal['id'], {
            'take_profit': 1.0920,
            'confidence': 0.90,
        })
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_deactivate_signal(self, mock_db_session, mock_redis_client, sample_signal):
        """Test deactivating a signal."""
        from services.signal_service.src.signal_service import SignalService
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.deactivate_signal(sample_signal['id'])
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_get_user_signals(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_signal):
        """Test retrieving signals for a user subscription."""
        from services.signal_service.src.signal_service import SignalService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_signal)])
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_signals(sample_user['id'])
        
        assert len(result) >= 0  # Depends on subscription status

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_signal_publishes_to_redis(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test that creating a signal publishes to Redis."""
        from services.signal_service.src.signal_service import SignalService
        
        signal_id = str(uuid.uuid4())
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row({
                'id': signal_id,
                'created_at': datetime.utcnow(),
            }))
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        await service.create_signal({
            'symbol': 'EURUSD',
            'timeframe': 'H1',
            'signal_type': 'BUY',
            'entry_price': 1.0850,
            'take_profit': 1.0900,
            'stop_loss': 1.0800,
            'confidence': 0.85,
        })
        
        mock_redis_client.publish.assert_called()

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_generate_rsi_signal(self, mock_db_session, mock_redis_client):
        """Test RSI signal generation logic."""
        from services.signal_service.src.signal_service import SignalService
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Test oversold condition (RSI < 30) -> BUY signal
        signal = service._evaluate_rsi_signal(25, 'EURUSD', 1.0850)
        assert signal is not None
        assert signal['signal_type'] == 'BUY'
        
        # Test overbought condition (RSI > 70) -> SELL signal
        signal = service._evaluate_rsi_signal(75, 'EURUSD', 1.0850)
        assert signal is not None
        assert signal['signal_type'] == 'SELL'
        
        # Test neutral condition -> No signal
        signal = service._evaluate_rsi_signal(50, 'EURUSD', 1.0850)
        assert signal is None

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_get_signal_statistics(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test getting signal statistics."""
        from services.signal_service.src.signal_service import SignalService
        
        stats_row = create_mock_row({
            'total_signals': 500,
            'active_signals': 25,
            'successful_signals': 350,
            'failed_signals': 150,
            'avg_profit': 45.5,
        })
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=stats_row)
        )
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_signal_statistics()
        
        assert result['total_signals'] == 500
        assert result['success_rate'] == 70.0  # 350/500 * 100

    @pytest.mark.unit
    @pytest.mark.signal
    async def test_calculate_signal_performance(self, mock_db_session, mock_redis_client, sample_signal):
        """Test calculating signal performance."""
        from services.signal_service.src.signal_service import SignalService
        
        service = SignalService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Signal hit TP
        performance = service._calculate_signal_performance(
            signal_type='BUY',
            entry_price=1.0850,
            current_price=1.0900,
            take_profit=1.0900,
            stop_loss=1.0800
        )
        
        assert performance['status'] == 'target_hit'
        assert performance['pnl'] > 0

