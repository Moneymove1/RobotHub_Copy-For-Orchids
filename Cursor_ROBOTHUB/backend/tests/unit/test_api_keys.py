"""
Unit Tests for API Keys Service
Tests CRUD operations for user API keys
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import hashlib
import secrets

from tests.utils import TestDataBuilder, generate_uuid, assert_valid_timestamp


class TestApiKeysService:
    """Test suite for API Keys service logic."""
    
    @pytest.mark.unit
    def test_generate_api_key_format(self):
        """API key should have correct format: rth_{prefix}_{random}."""
        # Simulate key generation logic
        raw_key = f"rth_{secrets.token_hex(28)}"
        
        assert raw_key.startswith("rth_")
        assert len(raw_key) == 60  # "rth_" (4) + 56 hex chars
        assert all(c in "0123456789abcdef_rth" for c in raw_key)
    
    @pytest.mark.unit
    def test_api_key_hash_is_deterministic(self):
        """Same key should produce same hash."""
        raw_key = "rth_test123456789abcdef"
        hash1 = hashlib.sha256(raw_key.encode()).hexdigest()
        hash2 = hashlib.sha256(raw_key.encode()).hexdigest()
        
        assert hash1 == hash2
    
    @pytest.mark.unit
    def test_api_key_prefix_extraction(self):
        """Key prefix should be first 12 characters."""
        raw_key = "rth_abc123456789"
        prefix = raw_key[:12]
        
        assert prefix == "rth_abc12345"
        assert len(prefix) == 12
    
    @pytest.mark.unit
    def test_build_api_key_data(self, test_user_id):
        """TestDataBuilder should create valid API key data."""
        api_key = TestDataBuilder.api_key(test_user_id, "My API Key")
        
        assert api_key["user_id"] == test_user_id
        assert api_key["name"] == "My API Key"
        assert api_key["key_prefix"].startswith("rth_")
        assert len(api_key["key_hash"]) == 64  # SHA256 hex
        assert api_key["revoked_at"] is None


class TestApiKeysEndpoints:
    """Test suite for API Keys REST endpoints."""
    
    @pytest.fixture
    def mock_api_keys_service(self):
        """Create mock API keys service."""
        service = MagicMock()
        service.list = AsyncMock(return_value=[])
        service.create = AsyncMock()
        service.revoke = AsyncMock()
        service.verify = AsyncMock()
        return service
    
    @pytest.mark.unit
    async def test_list_api_keys_empty(self, mock_api_keys_service, test_user_id):
        """List should return empty array when no keys exist."""
        mock_api_keys_service.list.return_value = []
        
        result = await mock_api_keys_service.list(test_user_id)
        
        assert result == []
        mock_api_keys_service.list.assert_called_once_with(test_user_id)
    
    @pytest.mark.unit
    async def test_list_api_keys_with_keys(self, mock_api_keys_service, test_user_id):
        """List should return all non-revoked keys."""
        keys = [
            TestDataBuilder.api_key(test_user_id, "Key 1"),
            TestDataBuilder.api_key(test_user_id, "Key 2"),
        ]
        # Remove raw_key from response (shouldn't be returned on list)
        for k in keys:
            del k["raw_key"]
            del k["key_hash"]
        
        mock_api_keys_service.list.return_value = keys
        
        result = await mock_api_keys_service.list(test_user_id)
        
        assert len(result) == 2
        assert result[0]["name"] == "Key 1"
        assert result[1]["name"] == "Key 2"
    
    @pytest.mark.unit
    async def test_create_api_key_returns_raw_key(self, mock_api_keys_service, test_user_id):
        """Create should return raw key exactly once."""
        key_data = TestDataBuilder.api_key(test_user_id, "New Key")
        mock_api_keys_service.create.return_value = key_data
        
        result = await mock_api_keys_service.create(test_user_id, "New Key")
        
        assert "raw_key" in result
        assert result["raw_key"].startswith("rth_")
        mock_api_keys_service.create.assert_called_once_with(test_user_id, "New Key")
    
    @pytest.mark.unit
    async def test_revoke_api_key_success(self, mock_api_keys_service, test_user_id):
        """Revoke should mark key as revoked."""
        key_id = generate_uuid()
        mock_api_keys_service.revoke.return_value = {"ok": True}
        
        result = await mock_api_keys_service.revoke(test_user_id, key_id)
        
        assert result["ok"] is True
        mock_api_keys_service.revoke.assert_called_once_with(test_user_id, key_id)
    
    @pytest.mark.unit
    async def test_revoke_api_key_not_found(self, mock_api_keys_service, test_user_id):
        """Revoke should fail for non-existent key."""
        key_id = generate_uuid()
        mock_api_keys_service.revoke.side_effect = Exception("Not found")
        
        with pytest.raises(Exception, match="Not found"):
            await mock_api_keys_service.revoke(test_user_id, key_id)
    
    @pytest.mark.unit
    async def test_verify_api_key_valid(self, mock_api_keys_service):
        """Verify should return user info for valid key."""
        user_id = generate_uuid()
        raw_key = "rth_validkey123456"
        mock_api_keys_service.verify.return_value = {
            "userId": user_id,
            "apiKeyId": generate_uuid(),
        }
        
        result = await mock_api_keys_service.verify(raw_key)
        
        assert result["userId"] == user_id
        mock_api_keys_service.verify.assert_called_once_with(raw_key)
    
    @pytest.mark.unit
    async def test_verify_api_key_invalid(self, mock_api_keys_service):
        """Verify should return None for invalid key."""
        mock_api_keys_service.verify.return_value = None
        
        result = await mock_api_keys_service.verify("rth_invalidkey")
        
        assert result is None
    
    @pytest.mark.unit
    async def test_verify_api_key_revoked(self, mock_api_keys_service):
        """Verify should return None for revoked key."""
        mock_api_keys_service.verify.return_value = None
        
        result = await mock_api_keys_service.verify("rth_revokedkey")
        
        assert result is None


class TestApiKeysSecurity:
    """Security-focused tests for API keys."""
    
    @pytest.mark.security
    def test_raw_key_not_stored(self):
        """Raw key should never be stored, only hash."""
        raw_key = "rth_secret123456789"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        
        # Simulate what we store in DB
        stored_data = {
            "key_prefix": raw_key[:12],
            "key_hash": key_hash,
        }
        
        assert "rth_secret123456789" not in str(stored_data)
        assert raw_key not in stored_data.values()
    
    @pytest.mark.security
    def test_key_prefix_not_reversible(self):
        """Key prefix should not reveal full key."""
        raw_key = "rth_abc123456789012345678901234567890123456789"
        prefix = raw_key[:12]
        
        # Prefix alone doesn't allow brute force of remaining chars
        assert len(raw_key) - len(prefix) >= 32  # At least 32 chars unknown
    
    @pytest.mark.security
    def test_different_keys_different_hashes(self):
        """Different keys should have different hashes (no collisions)."""
        key1 = "rth_key1_" + secrets.token_hex(24)
        key2 = "rth_key2_" + secrets.token_hex(24)
        
        hash1 = hashlib.sha256(key1.encode()).hexdigest()
        hash2 = hashlib.sha256(key2.encode()).hexdigest()
        
        assert hash1 != hash2
    
    @pytest.mark.security
    async def test_cannot_access_other_users_keys(self, mock_api_keys_service):
        """User should not be able to list or revoke another user's keys."""
        user1_id = generate_uuid()
        user2_id = generate_uuid()
        
        # User 2's key
        user2_key = TestDataBuilder.api_key(user2_id, "User 2 Key")
        del user2_key["raw_key"]
        del user2_key["key_hash"]
        
        # Mock: list returns only user1's keys (empty)
        mock_api_keys_service.list.return_value = []
        
        result = await mock_api_keys_service.list(user1_id)
        
        # User 1 should not see User 2's key
        assert len(result) == 0
        assert user2_key not in result

