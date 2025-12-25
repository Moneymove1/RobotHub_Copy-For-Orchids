"""
Test Helper Utilities
Common functions and assertions for testing
"""
import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import hashlib
import hmac


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


def generate_api_key() -> tuple[str, str]:
    """Generate a test API key and its hash.
    
    Returns:
        Tuple of (raw_key, key_hash)
    """
    import secrets
    raw_key = f"rth_test_{secrets.token_hex(28)}"
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    return raw_key, key_hash


def create_jwt_payload(
    user_id: str,
    email: str = "test@example.com",
    role: str = "member",
    expires_in_hours: int = 24,
    additional_claims: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a JWT payload for testing."""
    now = datetime.utcnow()
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=expires_in_hours)).timestamp()),
    }
    if additional_claims:
        payload.update(additional_claims)
    return payload


def sign_robot_config(config: Dict[str, Any], secret: str) -> str:
    """Sign a robot configuration with HMAC-SHA256."""
    config_str = json.dumps(config, sort_keys=True, separators=(",", ":"))
    signature = hmac.new(
        secret.encode(),
        config_str.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature


def verify_robot_config_signature(
    config: Dict[str, Any],
    signature: str,
    secret: str
) -> bool:
    """Verify a robot configuration signature."""
    expected = sign_robot_config(config, secret)
    return hmac.compare_digest(expected, signature)


class MockResponse:
    """Mock HTTP response for testing."""
    
    def __init__(
        self,
        status_code: int = 200,
        json_data: Optional[Dict[str, Any]] = None,
        text: str = "",
        headers: Optional[Dict[str, str]] = None,
    ):
        self.status_code = status_code
        self._json_data = json_data or {}
        self.text = text or json.dumps(self._json_data)
        self.headers = headers or {"Content-Type": "application/json"}
    
    def json(self) -> Dict[str, Any]:
        return self._json_data
    
    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")


class TestDataBuilder:
    """Builder for creating test data."""
    
    @staticmethod
    def user(
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        status: str = "active",
        role: str = "member",
        verified: bool = True,
    ) -> Dict[str, Any]:
        """Build a user test object."""
        uid = user_id or generate_uuid()
        return {
            "id": uid,
            "email": email or f"user-{uid[:8]}@test.com",
            "first_name": "Test",
            "last_name": "User",
            "status": status,
            "role": role,
            "email_verified": verified,
            "two_factor_enabled": False,
            "created_at": datetime.utcnow().isoformat(),
        }
    
    @staticmethod
    def robot(
        robot_id: Optional[str] = None,
        user_id: Optional[str] = None,
        status: str = "inactive",
        name: str = "Test Robot",
    ) -> Dict[str, Any]:
        """Build a robot test object."""
        return {
            "id": robot_id or generate_uuid(),
            "user_id": user_id or generate_uuid(),
            "name": name,
            "version": "1.0.0",
            "status": status,
            "execution_mode": "cloud",
            "balance": 10000.00,
            "equity": 10000.00,
            "total_trades": 0,
            "total_pnl": 0.00,
            "win_rate": 0.00,
            "config_json": {},
        }
    
    @staticmethod
    def product(
        product_id: Optional[str] = None,
        sku: Optional[str] = None,
        product_type: str = "robot",
        price: float = 8000.00,
    ) -> Dict[str, Any]:
        """Build a product test object."""
        pid = product_id or generate_uuid()
        return {
            "id": pid,
            "sku": sku or f"PROD_{pid[:8].upper()}",
            "name": f"Test {product_type.title()} Product",
            "type": product_type,
            "price": price,
            "currency": "USD",
            "billing_interval": "one_time" if product_type == "robot" else "monthly",
            "scopes_granted": [product_type],
            "limits": {},
            "is_active": True,
        }
    
    @staticmethod
    def entitlement(
        user_id: str,
        scope: str = "signals",
        limits: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Build an entitlement test object."""
        return {
            "id": generate_uuid(),
            "user_id": user_id,
            "scope": scope,
            "limits_json": limits or {},
            "starts_at": datetime.utcnow().isoformat(),
            "ends_at": None,
            "is_active": True,
        }
    
    @staticmethod
    def api_key(
        user_id: str,
        name: str = "Test API Key",
    ) -> Dict[str, Any]:
        """Build an API key test object."""
        raw_key, key_hash = generate_api_key()
        return {
            "id": generate_uuid(),
            "user_id": user_id,
            "name": name,
            "key_prefix": raw_key[:12],
            "key_hash": key_hash,
            "raw_key": raw_key,  # Only available at creation
            "last_used_at": None,
            "revoked_at": None,
            "created_at": datetime.utcnow().isoformat(),
        }
    
    @staticmethod
    def announcement(
        level: str = "info",
        is_published: bool = True,
    ) -> Dict[str, Any]:
        """Build an announcement test object."""
        return {
            "id": generate_uuid(),
            "title": "Test Announcement",
            "body": "This is a test announcement body.",
            "level": level,
            "is_published": is_published,
            "starts_at": datetime.utcnow().isoformat(),
            "ends_at": (datetime.utcnow() + timedelta(days=7)).isoformat(),
        }
    
    @staticmethod
    def payout_request(
        user_id: str,
        amount_cents: int = 10000,  # $100
        status: str = "pending",
    ) -> Dict[str, Any]:
        """Build a payout request test object."""
        return {
            "id": generate_uuid(),
            "user_id": user_id,
            "amount_cents": amount_cents,
            "currency": "USD",
            "method": "bank",
            "status": status,
            "details_json": {"account": "****1234"},
            "created_at": datetime.utcnow().isoformat(),
        }
    
    @staticmethod
    def onboarding_step(
        user_id: str,
        step_key: str = "verify_email",
        status: str = "pending",
    ) -> Dict[str, Any]:
        """Build an onboarding step test object."""
        return {
            "id": generate_uuid(),
            "user_id": user_id,
            "step_key": step_key,
            "status": status,
            "meta_json": {},
            "created_at": datetime.utcnow().isoformat(),
        }


# Assertion helpers
def assert_error_response(response: Any, expected_status: int, error_code: Optional[str] = None):
    """Assert that a response is an error with expected status."""
    assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}"
    if error_code:
        data = response.json()
        assert data.get("code") == error_code or error_code in str(data)


def assert_paginated_response(data: Dict[str, Any], expected_keys: List[str] = None):
    """Assert that a response is properly paginated."""
    expected_keys = expected_keys or ["items", "total", "page", "page_size"]
    for key in expected_keys:
        assert key in data, f"Missing pagination key: {key}"
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)
    assert data["total"] >= 0


def assert_valid_timestamp(ts: str):
    """Assert that a string is a valid ISO timestamp."""
    try:
        datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        raise AssertionError(f"Invalid timestamp: {ts}")

