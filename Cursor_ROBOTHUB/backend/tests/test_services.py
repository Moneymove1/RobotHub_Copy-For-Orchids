"""
Unit tests for backend services
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

# Test Copy Trading Service
class TestCopyTradingService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()
    
    @pytest.fixture
    def service(self, mock_db):
        from app.services.copy_trading_service import CopyTradingService
        return CopyTradingService(mock_db)
    
    @pytest.mark.asyncio
    async def test_follow_trader(self, service):
        result = await service.follow_trader(
            follower_id="user123",
            master_id="master456",
            settings={"risk_multiplier": 1.5}
        )
        
        assert result["follower_id"] == "user123"
        assert result["master_id"] == "master456"
        assert result["risk_multiplier"] == 1.5
        assert result["enabled"] is True
    
    @pytest.mark.asyncio
    async def test_unfollow_trader(self, service):
        result = await service.unfollow_trader(
            follower_id="user123",
            master_id="master456"
        )
        assert result is True
    
    @pytest.mark.asyncio
    async def test_get_copy_stats(self, service):
        result = await service.get_copy_stats("user123")
        
        assert "total_copied_trades" in result
        assert "total_profit" in result
        assert "win_rate" in result


# Test Analytics Service
class TestAnalyticsService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()
    
    @pytest.fixture
    def service(self, mock_db):
        from app.services.analytics_service import AnalyticsService
        return AnalyticsService(mock_db)
    
    @pytest.mark.asyncio
    async def test_get_trading_stats(self, service):
        result = await service.get_trading_stats("user123", "month")
        
        assert "total_pnl" in result
        assert "win_rate" in result
        assert "total_trades" in result
        assert result["period"] == "month"
    
    @pytest.mark.asyncio
    async def test_calculate_risk_metrics(self, service):
        result = await service.calculate_risk_metrics("user123")
        
        assert "sharpe_ratio" in result
        assert "max_drawdown" in result
        assert "var_95" in result
    
    @pytest.mark.asyncio
    async def test_generate_report(self, service):
        result = await service.generate_report("user123", "monthly")
        
        assert "generated_at" in result
        assert "stats" in result
        assert "risk_metrics" in result


# Test Referral Service
class TestReferralService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()
    
    @pytest.fixture
    def service(self, mock_db):
        from app.services.referral_service import ReferralService
        return ReferralService(mock_db)
    
    def test_generate_referral_code(self, service):
        code = service.generate_referral_code("user123")
        
        assert len(code) == 6
        assert code.isalnum()
    
    @pytest.mark.asyncio
    async def test_get_referral_stats(self, service):
        result = await service.get_referral_stats("user123")
        
        assert "total_referrals" in result
        assert "total_earnings" in result
        assert "referral_code" in result
    
    @pytest.mark.asyncio
    async def test_process_commission(self, service):
        result = await service.process_commission(
            referral_id="ref123",
            purchase_amount=100.0,
            product_name="Signals"
        )
        
        assert result["commission_amount"] == 10.0  # 10% of 100
        assert result["commission_rate"] == 0.10
    
    @pytest.mark.asyncio
    async def test_request_payout_insufficient_balance(self, service):
        with pytest.raises(ValueError, match="Minimum payout"):
            await service.request_payout("user123")


# Test Support Service
class TestSupportService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()
    
    @pytest.fixture
    def service(self, mock_db):
        from app.services.support_service import SupportService
        return SupportService(mock_db)
    
    @pytest.mark.asyncio
    async def test_create_ticket(self, service):
        result = await service.create_ticket(
            user_id="user123",
            subject="Test Issue",
            message="This is a test",
            priority="high"
        )
        
        assert result["user_id"] == "user123"
        assert result["subject"] == "Test Issue"
        assert result["status"] == "open"
        assert result["priority"] == "high"
    
    @pytest.mark.asyncio
    async def test_add_message(self, service):
        result = await service.add_message(
            ticket_id="ticket123",
            sender_id="user123",
            content="Test message",
            is_admin=False
        )
        
        assert result["content"] == "Test message"
        assert result["is_admin"] is False
    
    @pytest.mark.asyncio
    async def test_get_faqs(self, service):
        result = await service.get_faqs()
        
        assert isinstance(result, list)
        assert len(result) > 0
        assert "question" in result[0]
        assert "answer" in result[0]


# Test Trading Account Service
class TestTradingAccountService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()
    
    @pytest.fixture
    def service(self, mock_db):
        from app.services.trading_account_service import TradingAccountService
        return TradingAccountService(mock_db)
    
    def test_encrypt_decrypt_password(self, service):
        original = "mySecretPassword123"
        encrypted = service.encrypt_password(original)
        decrypted = service.decrypt_password(encrypted)
        
        assert encrypted != original
        assert decrypted == original
    
    @pytest.mark.asyncio
    async def test_validate_connection(self, service):
        result = await service.validate_connection(
            platform="MT5",
            server="ICMarketsSC-Live01",
            login="12345678",
            password="password"
        )
        
        assert result is True
    
    @pytest.mark.asyncio
    async def test_sync_account(self, service):
        result = await service.sync_account("user123", "acc123")
        
        assert "balance" in result
        assert "equity" in result
        assert "synced_at" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

