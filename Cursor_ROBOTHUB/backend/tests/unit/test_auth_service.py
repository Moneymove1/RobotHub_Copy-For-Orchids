"""
Unit tests for Auth Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import uuid
import jwt

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestAuthService:
    """Tests for authentication service."""

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_hash_password(self):
        """Test password hashing."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        password = "TestPassword123!"
        
        hashed = service.hash_password(password)
        
        assert hashed is not None
        assert hashed != password
        assert hashed.startswith('$2b$')

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_verify_password_success(self):
        """Test successful password verification."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        password = "TestPassword123!"
        hashed = service.hash_password(password)
        
        result = service.verify_password(password, hashed)
        
        assert result is True

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_verify_password_failure(self):
        """Test failed password verification."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        password = "TestPassword123!"
        wrong_password = "WrongPassword123!"
        hashed = service.hash_password(password)
        
        result = service.verify_password(wrong_password, hashed)
        
        assert result is False

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_generate_jwt_token(self):
        """Test JWT token generation."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        user_id = str(uuid.uuid4())
        email = "test@example.com"
        role = "user"
        
        with patch.dict(os.environ, {'JWT_SECRET': 'test-secret-key'}):
            token = service.generate_access_token(user_id, email, role)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 50

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_validate_jwt_token(self):
        """Test JWT token validation."""
        from services.auth_service.src.auth_service import AuthService
        
        secret = 'test-secret-key'
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        user_id = str(uuid.uuid4())
        email = "test@example.com"
        role = "user"
        
        with patch.dict(os.environ, {'JWT_SECRET': secret}):
            token = service.generate_access_token(user_id, email, role)
            payload = service.validate_token(token)
        
        assert payload is not None
        assert payload['sub'] == user_id
        assert payload['email'] == email
        assert payload['role'] == role

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_validate_expired_token(self):
        """Test validation of expired JWT token."""
        from services.auth_service.src.auth_service import AuthService
        
        secret = 'test-secret-key'
        user_id = str(uuid.uuid4())
        
        # Create an expired token
        expired_payload = {
            'sub': user_id,
            'email': 'test@example.com',
            'role': 'user',
            'exp': datetime.utcnow() - timedelta(hours=1),
            'iat': datetime.utcnow() - timedelta(hours=2),
        }
        expired_token = jwt.encode(expired_payload, secret, algorithm='HS256')
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        
        with patch.dict(os.environ, {'JWT_SECRET': secret}):
            result = service.validate_token(expired_token)
        
        assert result is None

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_register_user_success(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test successful user registration."""
        from services.auth_service.src.auth_service import AuthService
        
        user_id = str(uuid.uuid4())
        email = "newuser@example.com"
        
        # Mock database to return None for existing user check
        mock_db_session.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value=None)),  # No existing user
            MagicMock(fetchone=MagicMock(return_value=create_mock_row({
                'id': user_id,
                'email': email,
                'role': 'user',
            }))),  # Inserted user
        ]
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        with patch.dict(os.environ, {'JWT_SECRET': 'test-secret'}):
            result = await service.register(
                email=email,
                password="SecurePassword123!",
                first_name="New",
                last_name="User"
            )
        
        assert result['success'] is True
        assert 'user_id' in result

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_register_user_duplicate_email(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test registration with duplicate email."""
        from services.auth_service.src.auth_service import AuthService
        
        # Mock database to return existing user
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.register(
            email=sample_user['email'],
            password="SecurePassword123!",
            first_name="Test",
            last_name="User"
        )
        
        assert result['success'] is False
        assert 'error' in result

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_login_success(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test successful login."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Hash password and update sample_user
        password = "TestPassword123!"
        sample_user['password_hash'] = service.hash_password(password)
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        with patch.dict(os.environ, {'JWT_SECRET': 'test-secret'}):
            result = await service.login(
                email=sample_user['email'],
                password=password
            )
        
        assert result['success'] is True
        assert 'access_token' in result
        assert 'refresh_token' in result

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_login_invalid_password(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test login with invalid password."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        # Hash correct password
        sample_user['password_hash'] = service.hash_password("CorrectPassword123!")
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        result = await service.login(
            email=sample_user['email'],
            password="WrongPassword123!"
        )
        
        assert result['success'] is False

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_login_user_not_found(self, mock_db_session, mock_redis_client):
        """Test login with non-existent user."""
        from services.auth_service.src.auth_service import AuthService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=None)
        )
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.login(
            email="nonexistent@example.com",
            password="SomePassword123!"
        )
        
        assert result['success'] is False

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_logout(self, mock_db_session, mock_redis_client):
        """Test user logout."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        user_id = str(uuid.uuid4())
        refresh_token = str(uuid.uuid4())
        
        result = await service.logout(user_id, refresh_token)
        
        assert result['success'] is True
        mock_redis_client.delete.assert_called()

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_refresh_access_token(self, mock_db_session, mock_redis_client, create_mock_row, sample_user):
        """Test refreshing access token."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=mock_db_session, redis_client=mock_redis_client)
        user_id = sample_user['id']
        refresh_token = str(uuid.uuid4())
        
        # Mock Redis to return valid refresh token
        mock_redis_client.get.return_value = user_id
        
        # Mock database to return user
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_user))
        )
        
        with patch.dict(os.environ, {'JWT_SECRET': 'test-secret'}):
            result = await service.refresh_token(refresh_token)
        
        assert result['success'] is True
        assert 'access_token' in result

    @pytest.mark.unit
    @pytest.mark.auth
    async def test_password_validation(self):
        """Test password strength validation."""
        from services.auth_service.src.auth_service import AuthService
        
        service = AuthService(db_session=AsyncMock(), redis_client=AsyncMock())
        
        # Valid passwords
        assert service.validate_password_strength("SecurePass123!") is True
        assert service.validate_password_strength("MyP@ssw0rd!") is True
        
        # Invalid passwords
        assert service.validate_password_strength("short") is False
        assert service.validate_password_strength("nouppercase123!") is False
        assert service.validate_password_strength("NOLOWERCASE123!") is False
        assert service.validate_password_strength("NoNumbers!") is False

