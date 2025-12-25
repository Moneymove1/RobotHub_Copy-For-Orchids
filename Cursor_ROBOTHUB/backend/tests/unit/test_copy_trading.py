"""
Unit tests for Copy Trading Service
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from services.trading_service.src.copy_trading_service import (
    CopyTradingService,
    CopyMode,
    CopySettings,
    TradeSignal,
)


class TestCopyTradingService:
    """Test cases for CopyTradingService"""
    
    @pytest.fixture
    def service(self):
        """Create service instance"""
        return CopyTradingService()
    
    @pytest.fixture
    def sample_signal(self):
        """Create sample trade signal"""
        return TradeSignal(
            id="signal-1",
            master_id="master-123",
            symbol="EURUSD",
            action="open",
            direction="buy",
            lot_size=1.0,
            open_price=1.0850,
            stop_loss=1.0800,
            take_profit=1.0950,
            ticket=12345,
            timestamp=datetime.now()
        )
    
    @pytest.fixture
    def sample_settings(self):
        """Create sample copy settings"""
        return CopySettings(
            follower_id="follower-456",
            master_id="master-123",
            copy_mode=CopyMode.PROPORTIONAL,
            risk_multiplier=1.0,
            max_lot_size=10.0,
            min_lot_size=0.01,
            max_drawdown_percent=20.0,
            copy_stop_loss=True,
            copy_take_profit=True,
            reverse_trades=False,
            symbols_whitelist=None,
            symbols_blacklist=None,
            is_active=True
        )
    
    def test_check_symbol_allowed_no_filters(self, service, sample_settings):
        """Test symbol check with no filters"""
        assert service._check_symbol_allowed("EURUSD", sample_settings) is True
        assert service._check_symbol_allowed("GBPUSD", sample_settings) is True
    
    def test_check_symbol_allowed_whitelist(self, service, sample_settings):
        """Test symbol check with whitelist"""
        sample_settings.symbols_whitelist = ["EURUSD", "GBPUSD"]
        
        assert service._check_symbol_allowed("EURUSD", sample_settings) is True
        assert service._check_symbol_allowed("USDJPY", sample_settings) is False
    
    def test_check_symbol_allowed_blacklist(self, service, sample_settings):
        """Test symbol check with blacklist"""
        sample_settings.symbols_blacklist = ["XAUUSD", "BTCUSD"]
        
        assert service._check_symbol_allowed("EURUSD", sample_settings) is True
        assert service._check_symbol_allowed("XAUUSD", sample_settings) is False
    
    @pytest.mark.asyncio
    async def test_calculate_follower_lot_proportional(self, service, sample_signal, sample_settings):
        """Test proportional lot size calculation"""
        sample_settings.copy_mode = CopyMode.PROPORTIONAL
        
        with patch.object(service, '_get_follower_balance', return_value=5000), \
             patch.object(service, '_get_master_balance', return_value=10000):
            
            lot = await service._calculate_follower_lot(
                sample_signal, sample_settings, "follower-456"
            )
            
            # Follower has 50% of master's balance, so lot should be 0.5
            assert lot == 0.5
    
    @pytest.mark.asyncio
    async def test_calculate_follower_lot_fixed_lot(self, service, sample_signal, sample_settings):
        """Test fixed lot size calculation"""
        sample_settings.copy_mode = CopyMode.FIXED_LOT
        sample_settings.risk_multiplier = 0.5  # Used as fixed lot size
        
        with patch.object(service, '_get_follower_balance', return_value=5000):
            lot = await service._calculate_follower_lot(
                sample_signal, sample_settings, "follower-456"
            )
            
            assert lot == 0.5
    
    @pytest.mark.asyncio
    async def test_calculate_follower_lot_mirror(self, service, sample_signal, sample_settings):
        """Test mirror lot size calculation"""
        sample_settings.copy_mode = CopyMode.MIRROR
        
        lot = await service._calculate_follower_lot(
            sample_signal, sample_settings, "follower-456"
        )
        
        assert lot == sample_signal.lot_size
    
    @pytest.mark.asyncio
    async def test_calculate_follower_lot_respects_max(self, service, sample_signal, sample_settings):
        """Test lot size respects maximum limit"""
        sample_settings.copy_mode = CopyMode.MIRROR
        sample_settings.max_lot_size = 0.5
        sample_signal.lot_size = 2.0
        
        lot = await service._calculate_follower_lot(
            sample_signal, sample_settings, "follower-456"
        )
        
        assert lot == 0.5  # Capped at max


class TestCopyModes:
    """Test different copy modes"""
    
    def test_copy_mode_enum_values(self):
        """Test CopyMode enum has correct values"""
        assert CopyMode.PROPORTIONAL.value == "proportional"
        assert CopyMode.FIXED_LOT.value == "fixed_lot"
        assert CopyMode.FIXED_RISK.value == "fixed_risk"
        assert CopyMode.MIRROR.value == "mirror"
    
    def test_copy_mode_from_string(self):
        """Test creating CopyMode from string"""
        assert CopyMode("proportional") == CopyMode.PROPORTIONAL
        assert CopyMode("fixed_lot") == CopyMode.FIXED_LOT


class TestTradeSignal:
    """Test TradeSignal dataclass"""
    
    def test_trade_signal_creation(self):
        """Test creating TradeSignal"""
        signal = TradeSignal(
            id="test-1",
            master_id="master-1",
            symbol="EURUSD",
            action="open",
            direction="buy",
            lot_size=1.0,
            open_price=1.0850,
            stop_loss=1.0800,
            take_profit=1.0950,
            ticket=12345,
            timestamp=datetime.now()
        )
        
        assert signal.id == "test-1"
        assert signal.symbol == "EURUSD"
        assert signal.direction == "buy"
        assert signal.lot_size == 1.0


class TestCopySettings:
    """Test CopySettings dataclass"""
    
    def test_copy_settings_defaults(self):
        """Test CopySettings with defaults"""
        settings = CopySettings(
            follower_id="f-1",
            master_id="m-1",
            copy_mode=CopyMode.PROPORTIONAL,
            risk_multiplier=1.0,
            max_lot_size=10.0,
            min_lot_size=0.01,
            max_drawdown_percent=20.0,
            copy_stop_loss=True,
            copy_take_profit=True,
            reverse_trades=False,
            symbols_whitelist=None,
            symbols_blacklist=None,
            is_active=True
        )
        
        assert settings.copy_mode == CopyMode.PROPORTIONAL
        assert settings.risk_multiplier == 1.0
        assert settings.reverse_trades is False

