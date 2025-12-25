"""
Unit tests for TOTP (Two-Factor Authentication) Service
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import pyotp
from services.user_service.src.totp_service import TOTPService


class TestTOTPService:
    """Test cases for TOTPService"""
    
    @pytest.fixture
    def service(self):
        """Create service instance"""
        with patch('services.user_service.src.totp_service.EncryptionService'):
            return TOTPService()
    
    def test_generate_secret(self, service):
        """Test secret generation"""
        secret = service.generate_secret()
        
        assert secret is not None
        assert len(secret) == 32  # Base32 encoded
        # Verify it's valid base32
        assert secret.isalnum()
    
    def test_generate_totp(self, service):
        """Test TOTP code generation"""
        secret = pyotp.random_base32()
        code = service.generate_totp(secret)
        
        assert code is not None
        assert len(code) == 6
        assert code.isdigit()
    
    def test_verify_totp_valid(self, service):
        """Test TOTP verification with valid code"""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        code = totp.now()
        
        assert service.verify_totp(secret, code) is True
    
    def test_verify_totp_invalid(self, service):
        """Test TOTP verification with invalid code"""
        secret = pyotp.random_base32()
        
        assert service.verify_totp(secret, "000000") is False
        assert service.verify_totp(secret, "123456") is False
    
    def test_verify_totp_with_window(self, service):
        """Test TOTP verification with time window"""
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        
        # Current code should be valid
        code = totp.now()
        assert service.verify_totp(secret, code, window=1) is True
    
    def test_generate_provisioning_uri(self, service):
        """Test provisioning URI generation"""
        secret = "JBSWY3DPEHPK3PXP"
        email = "test@example.com"
        
        uri = service.generate_provisioning_uri(secret, email)
        
        assert uri.startswith("otpauth://totp/")
        assert "RobotTraderHub" in uri
        assert "test@example.com" in uri
        assert "secret=" in uri
    
    def test_generate_qr_code(self, service):
        """Test QR code generation"""
        uri = "otpauth://totp/RobotTraderHub:test@example.com?secret=JBSWY3DPEHPK3PXP&issuer=RobotTraderHub"
        
        qr_code = service.generate_qr_code(uri)
        
        assert qr_code.startswith("data:image/png;base64,")
        assert len(qr_code) > 100
    
    def test_generate_backup_codes(self, service):
        """Test backup code generation"""
        plain_codes, hashed_codes = service.generate_backup_codes()
        
        assert len(plain_codes) == service.BACKUP_CODE_COUNT
        assert len(hashed_codes) == service.BACKUP_CODE_COUNT
        
        # Check format (XXXX-XXXX)
        for code in plain_codes:
            assert len(code) == 9  # 8 chars + 1 hyphen
            assert "-" in code
        
        # Hashed codes should be different from plain
        for plain, hashed in zip(plain_codes, hashed_codes):
            assert plain != hashed
            assert len(hashed) == 64  # SHA256 hex length
    
    def test_hash_code(self, service):
        """Test backup code hashing"""
        code = "ABCD-1234"
        hashed = service._hash_code(code)
        
        assert len(hashed) == 64
        # Same input should produce same hash
        assert service._hash_code(code) == hashed
        # Different input should produce different hash
        assert service._hash_code("DIFFERENT") != hashed


class TestTOTPBackupCodes:
    """Test backup code functionality"""
    
    @pytest.fixture
    def service(self):
        with patch('services.user_service.src.totp_service.EncryptionService'):
            return TOTPService()
    
    def test_backup_codes_are_unique(self, service):
        """Test all backup codes are unique"""
        plain_codes, _ = service.generate_backup_codes()
        assert len(plain_codes) == len(set(plain_codes))
    
    def test_backup_code_format(self, service):
        """Test backup code format is correct"""
        plain_codes, _ = service.generate_backup_codes()
        
        for code in plain_codes:
            parts = code.split("-")
            assert len(parts) == 2
            assert len(parts[0]) == 4
            assert len(parts[1]) == 4
            assert parts[0].isalnum()
            assert parts[1].isalnum()


class TestTOTPEncryption:
    """Test TOTP secret encryption"""
    
    def test_encrypt_decrypt_secret(self):
        """Test secret encryption and decryption"""
        with patch('services.user_service.src.totp_service.EncryptionService') as MockEncryption:
            mock_instance = MagicMock()
            mock_instance.encrypt.return_value = "encrypted_secret"
            mock_instance.decrypt.return_value = "decrypted_secret"
            MockEncryption.return_value = mock_instance
            
            service = TOTPService()
            
            encrypted = service.encrypt_secret("original_secret")
            assert encrypted == "encrypted_secret"
            mock_instance.encrypt.assert_called_with("original_secret")
            
            decrypted = service.decrypt_secret("encrypted_secret")
            assert decrypted == "decrypted_secret"
            mock_instance.decrypt.assert_called_with("encrypted_secret")


class TestTOTPValidation:
    """Test TOTP validation edge cases"""
    
    @pytest.fixture
    def service(self):
        with patch('services.user_service.src.totp_service.EncryptionService'):
            return TOTPService()
    
    def test_verify_empty_code(self, service):
        """Test verification with empty code"""
        secret = pyotp.random_base32()
        
        assert service.verify_totp(secret, "") is False
    
    def test_verify_non_numeric_code(self, service):
        """Test verification with non-numeric code"""
        secret = pyotp.random_base32()
        
        assert service.verify_totp(secret, "abcdef") is False
    
    def test_verify_short_code(self, service):
        """Test verification with short code"""
        secret = pyotp.random_base32()
        
        assert service.verify_totp(secret, "123") is False
    
    def test_verify_long_code(self, service):
        """Test verification with long code"""
        secret = pyotp.random_base32()
        
        assert service.verify_totp(secret, "12345678") is False

