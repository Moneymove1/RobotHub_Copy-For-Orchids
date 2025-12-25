"""
RobotTraderHub - Pytest Configuration & Fixtures
Comprehensive testing framework for all backend services
"""
import pytest
import asyncio
import os
import uuid
from datetime import datetime, timedelta
from typing import Generator, AsyncGenerator, Dict, Any
from unittest.mock import MagicMock, AsyncMock
import asyncpg
import json

# Test environment setup
os.environ.setdefault("TESTING", "true")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-for-testing-only")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/robottraderhub_test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")


# ============================================================================
# ASYNC EVENT LOOP
# ============================================================================

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# DATABASE FIXTURES
# ============================================================================

@pytest.fixture
async def db_pool() -> AsyncGenerator[asyncpg.Pool, None]:
    """Create a test database connection pool."""
    pool = await asyncpg.create_pool(
        os.environ.get("DATABASE_URL"),
        min_size=1,
        max_size=5,
    )
    yield pool
    await pool.close()


@pytest.fixture
async def db_connection(db_pool) -> AsyncGenerator[asyncpg.Connection, None]:
    """Get a single database connection with transaction rollback."""
    async with db_pool.acquire() as conn:
        # Start transaction
        tr = conn.transaction()
        await tr.start()
        yield conn
        # Rollback to keep test isolation
        await tr.rollback()


@pytest.fixture
def mock_db_pool():
    """Mock database pool for unit tests without DB."""
    pool = MagicMock()
    pool.acquire = MagicMock(return_value=AsyncMock())
    return pool


# ============================================================================
# USER FIXTURES
# ============================================================================

@pytest.fixture
def test_user_id() -> str:
    """Generate a test user UUID."""
    return str(uuid.uuid4())


@pytest.fixture
def test_user(test_user_id: str) -> Dict[str, Any]:
    """Create a test user dictionary."""
    return {
        "id": test_user_id,
        "email": f"test-{test_user_id[:8]}@example.com",
        "first_name": "Test",
        "last_name": "User",
        "status": "active",
        "email_verified": True,
        "two_factor_enabled": False,
        "created_at": datetime.utcnow().isoformat(),
    }


@pytest.fixture
def admin_user(test_user_id: str) -> Dict[str, Any]:
    """Create an admin user dictionary."""
    return {
        "id": test_user_id,
        "email": f"admin-{test_user_id[:8]}@example.com",
        "first_name": "Admin",
        "last_name": "User",
        "status": "active",
        "role": "admin",
        "email_verified": True,
        "two_factor_enabled": True,
        "created_at": datetime.utcnow().isoformat(),
    }


@pytest.fixture
async def created_test_user(db_connection, test_user) -> Dict[str, Any]:
    """Actually create a test user in the database."""
    await db_connection.execute("""
        INSERT INTO users (id, email, password_hash, first_name, last_name, status, email_verified)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
    """, 
        uuid.UUID(test_user["id"]),
        test_user["email"],
        "$argon2id$v=19$m=65536,t=3,p=4$test_hash",  # Fake hash
        test_user["first_name"],
        test_user["last_name"],
        test_user["status"],
        test_user["email_verified"],
    )
    return test_user


# ============================================================================
# JWT / AUTH FIXTURES
# ============================================================================

@pytest.fixture
def jwt_secret() -> str:
    """Get JWT secret for testing."""
    return os.environ.get("JWT_SECRET", "test-jwt-secret")


@pytest.fixture
def valid_jwt_token(test_user: Dict[str, Any], jwt_secret: str) -> str:
    """Generate a valid JWT token for testing."""
    import jwt
    payload = {
        "sub": test_user["id"],
        "email": test_user["email"],
        "role": "member",
        "exp": datetime.utcnow() + timedelta(hours=24),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, jwt_secret, algorithm="HS256")


@pytest.fixture
def admin_jwt_token(admin_user: Dict[str, Any], jwt_secret: str) -> str:
    """Generate an admin JWT token for testing."""
    import jwt
    payload = {
        "sub": admin_user["id"],
        "email": admin_user["email"],
        "role": "admin",
        "exp": datetime.utcnow() + timedelta(hours=24),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, jwt_secret, algorithm="HS256")


@pytest.fixture
def expired_jwt_token(test_user: Dict[str, Any], jwt_secret: str) -> str:
    """Generate an expired JWT token for testing auth failures."""
    import jwt
    payload = {
        "sub": test_user["id"],
        "email": test_user["email"],
        "role": "member",
        "exp": datetime.utcnow() - timedelta(hours=1),  # Expired
        "iat": datetime.utcnow() - timedelta(hours=2),
    }
    return jwt.encode(payload, jwt_secret, algorithm="HS256")


# ============================================================================
# ENTITLEMENTS FIXTURES
# ============================================================================

@pytest.fixture
def signals_entitlements() -> Dict[str, Any]:
    """Entitlements for signals-only user."""
    return {
        "scopes": ["signals"],
        "limits": {"max_signals_per_day": 100},
    }


@pytest.fixture
def robot_entitlements() -> Dict[str, Any]:
    """Entitlements for robot user."""
    return {
        "scopes": ["robot", "signals"],
        "limits": {"max_robots": 3, "max_signals_per_day": 500},
    }


@pytest.fixture
def vip_entitlements() -> Dict[str, Any]:
    """Entitlements for VIP user."""
    return {
        "scopes": ["vip", "robot", "signals", "terminal", "community"],
        "limits": {"max_robots": 10, "max_signals_per_day": -1},
    }


# ============================================================================
# ROBOT FIXTURES
# ============================================================================

@pytest.fixture
def test_robot(test_user_id: str) -> Dict[str, Any]:
    """Create a test robot dictionary."""
    return {
        "id": str(uuid.uuid4()),
        "user_id": test_user_id,
        "name": "Test RSI Robot",
        "version": "1.0.0",
        "status": "inactive",
        "execution_mode": "cloud",
        "balance": 10000.00,
        "equity": 10500.00,
        "total_trades": 0,
        "total_pnl": 0.00,
        "win_rate": 0.00,
    }


@pytest.fixture
def robot_config() -> Dict[str, Any]:
    """Default robot configuration."""
    return {
        "rsi_period": 14,
        "rsi_overbought": 70,
        "rsi_oversold": 30,
        "lot_size": 0.01,
        "risk_per_trade": 2.0,
        "take_profit_pips": 50,
        "stop_loss_pips": 30,
        "max_trades_per_day": 10,
        "enabled_symbols": ["EURUSD", "GBPUSD"],
        "indicators": [],
    }


@pytest.fixture
def allowed_params_whitelist() -> Dict[str, Any]:
    """Whitelist of allowed robot parameters for modification."""
    return {
        "editable": {
            "rsi_period": {"type": "number", "min": 5, "max": 50},
            "rsi_overbought": {"type": "number", "min": 60, "max": 90},
            "rsi_oversold": {"type": "number", "min": 10, "max": 40},
            "lot_size": {"type": "number", "min": 0.01, "max": 10.0},
            "risk_per_trade": {"type": "number", "min": 0.5, "max": 10.0},
            "take_profit_pips": {"type": "number", "min": 10, "max": 500},
            "stop_loss_pips": {"type": "number", "min": 10, "max": 200},
            "max_trades_per_day": {"type": "number", "min": 1, "max": 50},
            "enabled_symbols": {"type": "string[]"},
            "indicators": {"type": "string[]"},
        },
        "locked": [
            "magic_number",
            "license_key",
            "server_url",
            "internal_settings",
        ],
    }


# ============================================================================
# API KEYS FIXTURES
# ============================================================================

@pytest.fixture
def test_api_key() -> Dict[str, Any]:
    """Test API key data."""
    return {
        "id": str(uuid.uuid4()),
        "name": "Test API Key",
        "key_prefix": "rth_test",
        "raw_key": "rth_test_" + "a" * 56,  # 64 char total
    }


# ============================================================================
# BILLING FIXTURES
# ============================================================================

@pytest.fixture
def test_product() -> Dict[str, Any]:
    """Test product/package data."""
    return {
        "id": str(uuid.uuid4()),
        "sku": "ROBOT_PREMIUM",
        "name": "Premium Robot Package",
        "type": "robot",
        "price": 8000.00,
        "currency": "USD",
        "billing_interval": "one_time",
        "scopes_granted": ["robot", "signals"],
        "limits": {"max_robots": 3},
        "is_active": True,
    }


@pytest.fixture
def test_addon() -> Dict[str, Any]:
    """Test indicator addon."""
    return {
        "id": str(uuid.uuid4()),
        "addon_type": "indicator",
        "name": "ADX",
        "price_cents": 5000,  # $50
        "currency": "USD",
        "is_active": True,
    }


# ============================================================================
# HTTP CLIENT FIXTURES (for integration tests)
# ============================================================================

@pytest.fixture
def mock_http_client():
    """Mock HTTP client for external service calls."""
    client = AsyncMock()
    client.get = AsyncMock(return_value=MagicMock(status_code=200, json=lambda: {}))
    client.post = AsyncMock(return_value=MagicMock(status_code=200, json=lambda: {}))
    client.put = AsyncMock(return_value=MagicMock(status_code=200, json=lambda: {}))
    client.delete = AsyncMock(return_value=MagicMock(status_code=204))
    return client


# ============================================================================
# FASTAPI TEST CLIENT FIXTURES
# ============================================================================

@pytest.fixture
def auth_headers(valid_jwt_token: str) -> Dict[str, str]:
    """Authorization headers for authenticated requests."""
    return {"Authorization": f"Bearer {valid_jwt_token}"}


@pytest.fixture
def admin_headers(admin_jwt_token: str) -> Dict[str, str]:
    """Authorization headers for admin requests."""
    return {"Authorization": f"Bearer {admin_jwt_token}"}


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def assert_valid_uuid(value: str) -> None:
    """Assert that a string is a valid UUID."""
    try:
        uuid.UUID(value)
    except ValueError:
        pytest.fail(f"Invalid UUID: {value}")


def assert_datetime_recent(dt_str: str, max_age_seconds: int = 60) -> None:
    """Assert that a datetime string is recent."""
    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    age = (datetime.now(dt.tzinfo) - dt).total_seconds()
    assert age < max_age_seconds, f"Datetime {dt_str} is too old ({age}s)"


# ============================================================================
# MARKERS
# ============================================================================

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: mark test as unit test")
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "e2e: mark test as end-to-end test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "security: mark test as security-related")
