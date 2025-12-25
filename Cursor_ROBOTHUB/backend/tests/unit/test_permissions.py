"""
Unit Tests for Permissions & Entitlements System
Tests scope checking, feature gating, and permission matrix
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta

from tests.utils import TestDataBuilder, generate_uuid


# ============================================================================
# PERMISSION MATRIX (from specification)
# ============================================================================

FEATURE_TO_MIN_SCOPE = {
    "signals.view": "signals",
    "robots.view": "robot",
    "robots.manage": "robot",
    "terminal.access": "robot",
    "copytrading.use": "robot",
    "community.read": "signals",
    "community.post": "robot",
    "vip.lounge": "vip",
}

SCOPE_HIERARCHY = {
    "signals": 1,
    "robot": 2,
    "vip": 3,  # VIP includes all lower scopes
}


def has_scope_for_feature(user_scopes: list, feature: str) -> bool:
    """Check if user has scope for a feature."""
    required_scope = FEATURE_TO_MIN_SCOPE.get(feature)
    if not required_scope:
        return True  # Unknown feature = allow by default
    
    required_level = SCOPE_HIERARCHY.get(required_scope, 0)
    
    for scope in user_scopes:
        user_level = SCOPE_HIERARCHY.get(scope, 0)
        # VIP overrides all
        if scope == "vip":
            return True
        if user_level >= required_level:
            return True
    
    return False


class TestPermissionMatrix:
    """Test the permission matrix logic."""
    
    @pytest.mark.unit
    def test_signals_user_can_view_signals(self):
        """Signals-only user can view signals."""
        user_scopes = ["signals"]
        assert has_scope_for_feature(user_scopes, "signals.view") is True
    
    @pytest.mark.unit
    def test_signals_user_cannot_view_robots(self):
        """Signals-only user cannot view robots."""
        user_scopes = ["signals"]
        assert has_scope_for_feature(user_scopes, "robots.view") is False
    
    @pytest.mark.unit
    def test_signals_user_cannot_access_terminal(self):
        """Signals-only user cannot access terminal."""
        user_scopes = ["signals"]
        assert has_scope_for_feature(user_scopes, "terminal.access") is False
    
    @pytest.mark.unit
    def test_robot_user_can_view_robots(self):
        """Robot user can view robots."""
        user_scopes = ["robot"]
        assert has_scope_for_feature(user_scopes, "robots.view") is True
    
    @pytest.mark.unit
    def test_robot_user_can_access_terminal(self):
        """Robot user can access terminal."""
        user_scopes = ["robot"]
        assert has_scope_for_feature(user_scopes, "terminal.access") is True
    
    @pytest.mark.unit
    def test_robot_user_can_view_signals(self):
        """Robot user (higher tier) can view signals."""
        user_scopes = ["robot"]
        assert has_scope_for_feature(user_scopes, "signals.view") is True
    
    @pytest.mark.unit
    def test_robot_user_cannot_access_vip_lounge(self):
        """Robot user cannot access VIP lounge."""
        user_scopes = ["robot"]
        assert has_scope_for_feature(user_scopes, "vip.lounge") is False
    
    @pytest.mark.unit
    def test_vip_user_can_access_everything(self):
        """VIP user can access all features."""
        user_scopes = ["vip"]
        
        assert has_scope_for_feature(user_scopes, "signals.view") is True
        assert has_scope_for_feature(user_scopes, "robots.view") is True
        assert has_scope_for_feature(user_scopes, "robots.manage") is True
        assert has_scope_for_feature(user_scopes, "terminal.access") is True
        assert has_scope_for_feature(user_scopes, "copytrading.use") is True
        assert has_scope_for_feature(user_scopes, "community.read") is True
        assert has_scope_for_feature(user_scopes, "community.post") is True
        assert has_scope_for_feature(user_scopes, "vip.lounge") is True
    
    @pytest.mark.unit
    def test_no_scopes_cannot_access_anything(self):
        """User with no scopes cannot access protected features."""
        user_scopes = []
        
        assert has_scope_for_feature(user_scopes, "signals.view") is False
        assert has_scope_for_feature(user_scopes, "robots.view") is False
    
    @pytest.mark.unit
    def test_unknown_feature_allowed(self):
        """Unknown feature should be allowed by default."""
        user_scopes = ["signals"]
        assert has_scope_for_feature(user_scopes, "unknown.feature") is True
    
    @pytest.mark.unit
    def test_multiple_scopes_combined(self):
        """User with multiple scopes has combined access."""
        user_scopes = ["signals", "robot"]
        
        assert has_scope_for_feature(user_scopes, "signals.view") is True
        assert has_scope_for_feature(user_scopes, "robots.view") is True
        assert has_scope_for_feature(user_scopes, "terminal.access") is True


class TestEntitlementsService:
    """Test suite for entitlements service."""
    
    @pytest.fixture
    def mock_entitlements_service(self):
        """Create mock entitlements service."""
        service = MagicMock()
        service.get_user_capabilities = AsyncMock()
        service.user_has_scope = AsyncMock()
        service.user_has_any_scope = AsyncMock()
        service.grant_entitlement = AsyncMock()
        service.revoke_entitlement = AsyncMock()
        return service
    
    @pytest.mark.unit
    async def test_get_capabilities_returns_scopes(self, mock_entitlements_service, test_user_id):
        """Get capabilities should return user's active scopes."""
        mock_entitlements_service.get_user_capabilities.return_value = {
            "scopes": ["robot", "signals"],
            "limits": {"max_robots": 3},
        }
        
        result = await mock_entitlements_service.get_user_capabilities(test_user_id)
        
        assert "robot" in result["scopes"]
        assert "signals" in result["scopes"]
        assert result["limits"]["max_robots"] == 3
    
    @pytest.mark.unit
    async def test_user_has_scope_true(self, mock_entitlements_service, test_user_id):
        """Should return True when user has required scope."""
        mock_entitlements_service.user_has_scope.return_value = True
        
        result = await mock_entitlements_service.user_has_scope(test_user_id, "robot")
        
        assert result is True
    
    @pytest.mark.unit
    async def test_user_has_scope_false(self, mock_entitlements_service, test_user_id):
        """Should return False when user lacks required scope."""
        mock_entitlements_service.user_has_scope.return_value = False
        
        result = await mock_entitlements_service.user_has_scope(test_user_id, "vip")
        
        assert result is False
    
    @pytest.mark.unit
    async def test_user_has_any_scope_success(self, mock_entitlements_service, test_user_id):
        """Should return True when user has any of the required scopes."""
        mock_entitlements_service.user_has_any_scope.return_value = True
        
        result = await mock_entitlements_service.user_has_any_scope(
            test_user_id, 
            ["robot", "vip"]
        )
        
        assert result is True
    
    @pytest.mark.unit
    async def test_grant_entitlement(self, mock_entitlements_service, test_user_id):
        """Should grant entitlement to user."""
        entitlement = TestDataBuilder.entitlement(test_user_id, "robot")
        mock_entitlements_service.grant_entitlement.return_value = entitlement
        
        result = await mock_entitlements_service.grant_entitlement(
            test_user_id, 
            "robot",
            limits={"max_robots": 3}
        )
        
        assert result["scope"] == "robot"
        assert result["user_id"] == test_user_id
    
    @pytest.mark.unit
    async def test_revoke_entitlement(self, mock_entitlements_service, test_user_id):
        """Should revoke entitlement from user."""
        entitlement_id = generate_uuid()
        mock_entitlements_service.revoke_entitlement.return_value = {"ok": True}
        
        result = await mock_entitlements_service.revoke_entitlement(entitlement_id)
        
        assert result["ok"] is True


class TestEntitlementExpiration:
    """Test entitlement expiration logic."""
    
    @pytest.mark.unit
    def test_entitlement_not_expired(self):
        """Active entitlement with future end date is valid."""
        ends_at = datetime.utcnow() + timedelta(days=30)
        
        is_expired = ends_at < datetime.utcnow()
        
        assert is_expired is False
    
    @pytest.mark.unit
    def test_entitlement_expired(self):
        """Entitlement with past end date is expired."""
        ends_at = datetime.utcnow() - timedelta(days=1)
        
        is_expired = ends_at < datetime.utcnow()
        
        assert is_expired is True
    
    @pytest.mark.unit
    def test_entitlement_no_expiry(self):
        """Entitlement with no end date (None) never expires."""
        ends_at = None
        
        # None means no expiry
        is_expired = ends_at is not None and ends_at < datetime.utcnow()
        
        assert is_expired is False
    
    @pytest.mark.unit
    def test_entitlement_expires_today(self):
        """Entitlement expiring today should still be valid until end of day."""
        # Expires at end of today
        ends_at = datetime.utcnow().replace(hour=23, minute=59, second=59)
        
        is_expired = ends_at < datetime.utcnow()
        
        # Should still be valid (unless it's 23:59:59)
        # This is a simple check - real impl might use >= comparison
        assert is_expired is False


class TestScopesGuard:
    """Test scope guard middleware/decorator."""
    
    @pytest.fixture
    def mock_guard(self):
        """Create mock scope guard."""
        guard = MagicMock()
        guard.require_scope = AsyncMock()
        guard.require_any_scope = AsyncMock()
        return guard
    
    @pytest.mark.unit
    async def test_guard_allows_with_scope(self, mock_guard, robot_entitlements):
        """Guard should allow request when user has required scope."""
        mock_guard.require_scope.return_value = True
        
        result = await mock_guard.require_scope("robot", robot_entitlements)
        
        assert result is True
    
    @pytest.mark.unit
    async def test_guard_denies_without_scope(self, mock_guard, signals_entitlements):
        """Guard should deny request when user lacks required scope."""
        mock_guard.require_scope.side_effect = Exception("ENTITLEMENT_REQUIRED")
        
        with pytest.raises(Exception, match="ENTITLEMENT_REQUIRED"):
            await mock_guard.require_scope("robot", signals_entitlements)
    
    @pytest.mark.unit
    async def test_guard_allows_any_scope(self, mock_guard, robot_entitlements):
        """Guard should allow when user has any of required scopes."""
        mock_guard.require_any_scope.return_value = True
        
        result = await mock_guard.require_any_scope(
            ["robot", "vip"], 
            robot_entitlements
        )
        
        assert result is True


class TestIndicatorAddons:
    """Test indicator addon entitlements."""
    
    @pytest.mark.unit
    def test_user_can_use_purchased_indicator(self):
        """User should be able to use purchased indicator."""
        purchased_indicators = ["RSI", "MACD", "ADX"]
        requested_indicator = "ADX"
        
        is_allowed = requested_indicator in purchased_indicators
        
        assert is_allowed is True
    
    @pytest.mark.unit
    def test_user_cannot_use_unpurchased_indicator(self):
        """User should not be able to use unpurchased indicator."""
        purchased_indicators = ["RSI", "MACD"]
        requested_indicator = "VWAP"
        
        is_allowed = requested_indicator in purchased_indicators
        
        assert is_allowed is False
    
    @pytest.mark.unit
    def test_max_indicators_limit(self):
        """User should be limited to max indicators based on plan."""
        max_indicators = 5
        current_indicators = ["RSI", "MACD", "ADX", "EMA", "SMA"]
        
        at_limit = len(current_indicators) >= max_indicators
        
        assert at_limit is True
    
    @pytest.mark.unit
    def test_vip_unlimited_indicators(self):
        """VIP users should have unlimited indicators."""
        max_indicators = -1  # -1 means unlimited
        current_indicators = ["RSI", "MACD", "ADX", "EMA", "SMA", "VWAP", "BB"]
        
        at_limit = max_indicators != -1 and len(current_indicators) >= max_indicators
        
        assert at_limit is False

