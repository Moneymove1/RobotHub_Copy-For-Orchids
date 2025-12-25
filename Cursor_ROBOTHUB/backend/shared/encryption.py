"""
Encryption Service for Sensitive Data
Used for MT5 credentials and other sensitive information
"""
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import logging

logger = logging.getLogger(__name__)

class EncryptionService:
    """Service for encrypting and decrypting sensitive data"""
    
    def __init__(self, encryption_key: str = None):
        """
        Initialize encryption service
        
        Args:
            encryption_key: Base64 encoded Fernet key. If not provided, will use ENCRYPTION_KEY env var
        """
        if encryption_key:
            self.key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
        else:
            key_string = os.getenv('ENCRYPTION_KEY')
            if not key_string:
                raise ValueError("ENCRYPTION_KEY environment variable not set")
            
            # If it's a password, derive a key from it
            if len(key_string) < 32:
                self.key = self._derive_key_from_password(key_string)
            else:
                self.key = key_string.encode() if isinstance(key_string, str) else key_string
        
        self.cipher = Fernet(self.key)
    
    def _derive_key_from_password(self, password: str) -> bytes:
        """Derive a Fernet key from a password"""
        password_bytes = password.encode()
        salt = os.getenv('ENCRYPTION_SALT', 'robot_trader_hub_salt').encode()
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password_bytes))
        return key
    
    def encrypt(self, data: str) -> str:
        """
        Encrypt sensitive data
        
        Args:
            data: Plain text data to encrypt
            
        Returns:
            Encrypted data as base64 string
        """
        try:
            if not data:
                return ""
            
            encrypted_bytes = self.cipher.encrypt(data.encode('utf-8'))
            return base64.urlsafe_b64encode(encrypted_bytes).decode('utf-8')
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt sensitive data
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            
        Returns:
            Decrypted plain text
        """
        try:
            if not encrypted_data:
                return ""
            
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode('utf-8'))
            decrypted_bytes = self.cipher.decrypt(encrypted_bytes)
            return decrypted_bytes.decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise
    
    def encrypt_dict(self, data: dict) -> str:
        """Encrypt a dictionary by JSON encoding first"""
        import json
        json_string = json.dumps(data)
        return self.encrypt(json_string)
    
    def decrypt_dict(self, encrypted_data: str) -> dict:
        """Decrypt and parse JSON dictionary"""
        import json
        json_string = self.decrypt(encrypted_data)
        return json.loads(json_string)
    
    @staticmethod
    def generate_key() -> str:
        """Generate a new Fernet key for use as ENCRYPTION_KEY"""
        key = Fernet.generate_key()
        return key.decode('utf-8')

# Global encryption service instance
encryption_service = EncryptionService()

