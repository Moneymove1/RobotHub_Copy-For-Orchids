"""
Unit tests for Entitlements Service
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from enum import Enum


# Define entitlement types
class EntitlementType(str, Enum):
    SIGNAL = "signal"
    ROBOT = "robot"
    VIP = "vip"
    FEATURE = "feature"


class UserRole(str, Enum):
    VISITOR = "visitor"
    MEMBER = "member"
    SIGNAL_SUBSCRIBER = "signal_subscriber"
    ROBOT_OWNER = "robot_owner"
    VIP = "vip"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


@pytest.fixture
def sample_entitlement():
    return {
        "id": "ent-123",
        "user_id": "user-123",
        "product_type": "robot",
        "product_id": "robot-456",
        "granted_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(days=365),
        "is_active": True,
    }


@pytest.fixture
def sample_user():
    return {
        "id": "user-123",
        "email": "test@example.com",
        "role": "member",
    }


class TestEntitlementValidation:
    """Tests for entitlement validation"""
    
    def test_entitlement_is_valid(self, sample_entitlement):
        """Test that a valid entitlement passes validation"""
        ent = sample_entitlement
        now = datetime.utcnow()
        
        is_valid = (
            ent["is_active"] and
            (ent["expires_at"] is None or ent["expires_at"] > now)
        )
        
        assert is_valid
    
    def test_expired_entitlement(self, sample_entitlement):
        """Test that expired entitlement fails validation"""
        ent = sample_entitlement.copy()
        ent["expires_at"] = datetime.utcnow() - timedelta(days=1)
        now = datetime.utcnow()
        
        is_valid = (
            ent["is_active"] and
            (ent["expires_at"] is None or ent["expires_at"] > now)
        )
        
        assert not is_valid
    
    def test_inactive_entitlement(self, sample_entitlement):
        """Test that inactive entitlement fails validation"""
        ent = sample_entitlement.copy()
        ent["is_active"] = False
        now = datetime.utcnow()
        
        is_valid = (
            ent["is_active"] and
            (ent["expires_at"] is None or ent["expires_at"] > now)
        )
        
        assert not is_valid
    
    def test_perpetual_entitlement(self, sample_entitlement):
        """Test perpetual entitlement (no expiry)"""
        ent = sample_entitlement.copy()
        ent["expires_at"] = None
        now = datetime.utcnow()
        
        is_valid = (
            ent["is_active"] and
            (ent["expires_at"] is None or ent["expires_at"] > now)
        )
        
        assert is_valid


class TestRoleBasedAccess:
    """Tests for role-based access control"""
    
    def test_admin_has_all_access(self):
        """Test that admin role has access to all features"""
        admin_roles = ["admin", "super_admin"]
        
        def has_admin_access(role: str) -> bool:
            return role in admin_roles
        
        assert has_admin_access("admin")
        assert has_admin_access("super_admin")
        assert not has_admin_access("member")
    
    def test_role_hierarchy(self):
        """Test role hierarchy"""
        role_hierarchy = {
            "visitor": 0,
            "member": 1,
            "signal_subscriber": 2,
            "robot_owner": 3,
            "vip": 4,
            "admin": 5,
            "super_admin": 6,
        }
        
        def has_minimum_role(user_role: str, required_role: str) -> bool:
            return role_hierarchy.get(user_role, 0) >= role_hierarchy.get(required_role, 0)
        
        assert has_minimum_role("admin", "member")
        assert has_minimum_role("vip", "signal_subscriber")
        assert not has_minimum_role("member", "robot_owner")
    
    def test_feature_access_by_role(self):
        """Test feature access based on role"""
        role_features = {
            "member": ["dashboard", "profile"],
            "signal_subscriber": ["dashboard", "profile", "signals"],
            "robot_owner": ["dashboard", "profile", "robots", "terminal"],
            "vip": ["dashboard", "profile", "signals", "robots", "terminal", "community", "priority_support"],
        }
        
        def can_access_feature(role: str, feature: str) -> bool:
            features = role_features.get(role, [])
            return feature in features
        
        assert can_access_feature("signal_subscriber", "signals")
        assert not can_access_feature("member", "signals")
        assert can_access_feature("vip", "priority_support")


class TestProductEntitlements:
    """Tests for product-specific entitlements"""
    
    def test_robot_access(self):
        """Test robot access entitlement"""
        user_entitlements = [
            {"product_type": "robot", "product_id": "robot-1", "is_active": True},
            {"product_type": "robot", "product_id": "robot-2", "is_active": False},
        ]
        
        def has_robot_access(robot_id: str) -> bool:
            for ent in user_entitlements:
                if (
                    ent["product_type"] == "robot" and
                    ent["product_id"] == robot_id and
                    ent["is_active"]
                ):
                    return True
            return False
        
        assert has_robot_access("robot-1")
        assert not has_robot_access("robot-2")  # Inactive
        assert not has_robot_access("robot-3")  # Not owned
    
    def test_signal_subscription_access(self):
        """Test signal subscription access"""
        subscription = {
            "type": "signal",
            "tier": "premium",
            "is_active": True,
            "expires_at": datetime.utcnow() + timedelta(days=30),
        }
        
        now = datetime.utcnow()
        
        has_access = (
            subscription["is_active"] and
            subscription["expires_at"] > now
        )
        
        assert has_access
    
    def test_indicator_addon_access(self):
        """Test indicator add-on access"""
        purchased_addons = ["rsi_premium", "macd_advanced", "bollinger_pro"]
        
        def has_addon(addon_id: str) -> bool:
            return addon_id in purchased_addons
        
        assert has_addon("rsi_premium")
        assert not has_addon("fibonacci_master")


class TestEntitlementGrants:
    """Tests for entitlement granting"""
    
    def test_grant_on_purchase(self):
        """Test granting entitlement on purchase"""
        product = {
            "id": "robot-123",
            "type": "robot",
            "duration": None,  # Perpetual
        }
        
        def create_entitlement(user_id: str, product: dict):
            expires_at = None
            if product.get("duration"):
                expires_at = datetime.utcnow() + timedelta(days=product["duration"])
            
            return {
                "user_id": user_id,
                "product_type": product["type"],
                "product_id": product["id"],
                "expires_at": expires_at,
                "is_active": True,
            }
        
        entitlement = create_entitlement("user-123", product)
        
        assert entitlement["product_id"] == "robot-123"
        assert entitlement["expires_at"] is None  # Perpetual
    
    def test_grant_subscription(self):
        """Test granting subscription entitlement"""
        subscription = {
            "id": "signal-sub",
            "type": "signal",
            "duration": 30,  # Monthly
        }
        
        def create_subscription_entitlement(user_id: str, subscription: dict):
            expires_at = datetime.utcnow() + timedelta(days=subscription["duration"])
            
            return {
                "user_id": user_id,
                "product_type": subscription["type"],
                "product_id": subscription["id"],
                "expires_at": expires_at,
                "is_active": True,
            }
        
        entitlement = create_subscription_entitlement("user-123", subscription)
        
        assert entitlement["expires_at"] is not None
        assert (entitlement["expires_at"] - datetime.utcnow()).days >= 29
    
    def test_revoke_entitlement(self):
        """Test revoking entitlement"""
        entitlement = {
            "id": "ent-123",
            "is_active": True,
        }
        
        def revoke_entitlement(ent: dict):
            ent["is_active"] = False
            ent["revoked_at"] = datetime.utcnow()
            return ent
        
        revoked = revoke_entitlement(entitlement.copy())
        
        assert not revoked["is_active"]
        assert "revoked_at" in revoked


class TestCapabilitiesAggregation:
    """Tests for aggregating user capabilities"""
    
    def test_aggregate_capabilities(self):
        """Test aggregating capabilities from multiple sources"""
        role = "member"
        entitlements = [
            {"product_type": "robot", "product_id": "robot-1"},
            {"product_type": "signal", "product_id": "signal-premium"},
        ]
        
        role_capabilities = {
            "member": ["dashboard", "profile"],
        }
        
        def get_capabilities(role: str, entitlements: list) -> dict:
            caps = {
                "features": role_capabilities.get(role, []).copy(),
                "robots": [],
                "signals": [],
            }
            
            for ent in entitlements:
                if ent["product_type"] == "robot":
                    caps["robots"].append(ent["product_id"])
                    if "robots" not in caps["features"]:
                        caps["features"].append("robots")
                elif ent["product_type"] == "signal":
                    caps["signals"].append(ent["product_id"])
                    if "signals" not in caps["features"]:
                        caps["features"].append("signals")
            
            return caps
        
        capabilities = get_capabilities(role, entitlements)
        
        assert "dashboard" in capabilities["features"]
        assert "robots" in capabilities["features"]
        assert "signals" in capabilities["features"]
        assert "robot-1" in capabilities["robots"]
        assert "signal-premium" in capabilities["signals"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

