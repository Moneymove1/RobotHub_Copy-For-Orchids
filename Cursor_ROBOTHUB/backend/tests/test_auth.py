"""
Tests for Auth Service
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Test configuration
TEST_DATABASE_URL = "postgresql+asyncpg://test_user:test_pass@localhost:5432/test_db"


@pytest.fixture
def test_client():
    """Create test client"""
    from backend.services.auth_service.src.main import app
    return TestClient(app)


@pytest.mark.asyncio
async def test_register_user(test_client):
    """Test user registration"""
    response = test_client.post("/register", json={
        "email": "test@example.com",
        "password": "TestPass123!",
        "first_name": "Test",
        "last_name": "User"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "user_id" in data


@pytest.mark.asyncio
async def test_login_success(test_client):
    """Test successful login"""
    # First register
    test_client.post("/register", json={
        "email": "login@example.com",
        "password": "TestPass123!",
    })
    
    # Then login
    response = test_client.post("/login", json={
        "email": "login@example.com",
        "password": "TestPass123!",
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "tokens" in data


@pytest.mark.asyncio
async def test_login_failure(test_client):
    """Test failed login"""
    response = test_client.post("/login", json={
        "email": "nonexistent@example.com",
        "password": "WrongPass123!",
    })
    
    assert response.status_code == 401
    data = response.json()
    assert data["detail"] == "Invalid credentials"


@pytest.mark.asyncio
async def test_token_refresh(test_client):
    """Test token refresh"""
    # Register and login
    register_response = test_client.post("/register", json={
        "email": "refresh@example.com",
        "password": "TestPass123!",
    })
    
    login_response = test_client.post("/login", json={
        "email": "refresh@example.com",
        "password": "TestPass123!",
    })
    
    refresh_token = login_response.json()["tokens"]["refresh_token"]
    
    # Refresh
    response = test_client.post("/refresh", json={
        "refresh_token": refresh_token
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "tokens" in data

