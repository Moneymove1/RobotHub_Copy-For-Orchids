"""
Encryption Service
Encrypts and decrypts sensitive data like MT5 passwords
"""
import os
import base64
import logging
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from app.core.config import settings


logger = logging.getLogger(__name__)


class EncryptionService:
    """Service for encrypting and decrypting sensitive data"""
    
    def __init__(self):
        # Get encryption key from environment or generate one
        encryption_key = getattr(settings, 'ENCRYPTION_KEY', None)
        
        if not encryption_key:
            # Generate key from SECRET_KEY for development
            logger.warning("ENCRYPTION_KEY not set, deriving from SECRET_KEY")
            secret_key = getattr(settings, 'SECRET_KEY', 'default-secret-key')
            encryption_key = self._derive_key_from_password(secret_key)
        
        self.fernet = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)
    
    def _derive_key_from_password(self, password: str, salt: bytes = None) -> bytes:
        """Derive a Fernet-compatible key from a password"""
        if salt is None:
            # Use a fixed salt for consistency (in production, use unique salts per record)
            salt = b'robottraderhub_salt_2024'
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def encrypt(self, plain_text: str) -> str:
        """
        Encrypt plain text
        
        Args:
            plain_text: Text to encrypt
        
        Returns:
            Base64-encoded encrypted text
        """
        try:
            encrypted = self.fernet.encrypt(plain_text.encode())
            return encrypted.decode()
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise
    
    def decrypt(self, encrypted_text: str) -> str:
        """
        Decrypt encrypted text
        
        Args:
            encrypted_text: Base64-encoded encrypted text
        
        Returns:
            Decrypted plain text
        """
        try:
            decrypted = self.fernet.decrypt(encrypted_text.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise
    
    def encrypt_mt5_password(self, password: str) -> str:
        """
        Encrypt MT5 password
        
        Args:
            password: MT5 plain text password
        
        Returns:
            Encrypted password
        """
        return self.encrypt(password)
    
    def decrypt_mt5_password(self, encrypted_password: str) -> str:
        """
        Decrypt MT5 password
        
        Args:
            encrypted_password: Encrypted MT5 password
        
        Returns:
            Plain text password
        """
        return self.decrypt(encrypted_password)


# Singleton instance
_encryption_service = None


def get_encryption_service() -> EncryptionService:
    """Get or create encryption service instance"""
    global _encryption_service
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    return _encryption_service


# Convenience functions
def encrypt_password(password: str) -> str:
    """Encrypt a password"""
    service = get_encryption_service()
    return service.encrypt_mt5_password(password)


def decrypt_password(encrypted_password: str) -> str:
    """Decrypt a password"""
    service = get_encryption_service()
    return service.decrypt_mt5_password(encrypted_password)
