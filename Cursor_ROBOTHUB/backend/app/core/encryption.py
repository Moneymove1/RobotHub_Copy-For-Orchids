"""
Encryption Utilities for RobotTraderHub
Provides Fernet encryption for sensitive data like strategy weights
"""
import os
import json
import base64
import hashlib
import logging
from typing import Any, Dict, Optional, Union
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class EncryptionError(Exception):
    """Custom exception for encryption errors"""
    pass


class EncryptionService:
    """
    Fernet-based encryption service for sensitive data
    
    Uses:
    - STRATEGY_ENCRYPTION_KEY for strategy weights
    - ROBOT_MASTER_KEY for robot configurations
    - General encryption for other sensitive data
    """
    
    def __init__(self, key: Optional[str] = None):
        """
        Initialize with encryption key
        
        Args:
            key: Encryption key (or uses STRATEGY_ENCRYPTION_KEY env var)
        """
        self._key = key or os.getenv("STRATEGY_ENCRYPTION_KEY")
        self._cipher: Optional[Fernet] = None
        
        if self._key:
            self._initialize_cipher()
    
    def _initialize_cipher(self):
        """Initialize Fernet cipher from key"""
        try:
            # Convert key to 32 bytes using SHA-256
            key_bytes = hashlib.sha256(self._key.encode()).digest()
            fernet_key = base64.urlsafe_b64encode(key_bytes)
            self._cipher = Fernet(fernet_key)
            logger.info("Encryption service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize encryption: {e}")
            raise EncryptionError(f"Encryption initialization failed: {e}")
    
    @property
    def is_available(self) -> bool:
        """Check if encryption is available"""
        return self._cipher is not None
    
    def encrypt(self, data: Union[str, bytes, Dict, Any]) -> bytes:
        """
        Encrypt data
        
        Args:
            data: Data to encrypt (string, bytes, or JSON-serializable object)
            
        Returns:
            Encrypted bytes
        """
        if not self._cipher:
            raise EncryptionError("Encryption key not configured")
        
        # Convert to bytes
        if isinstance(data, dict) or isinstance(data, list):
            data_bytes = json.dumps(data, sort_keys=True).encode("utf-8")
        elif isinstance(data, str):
            data_bytes = data.encode("utf-8")
        elif isinstance(data, bytes):
            data_bytes = data
        else:
            data_bytes = json.dumps(data).encode("utf-8")
        
        return self._cipher.encrypt(data_bytes)
    
    def decrypt(self, encrypted_data: bytes) -> bytes:
        """
        Decrypt data
        
        Args:
            encrypted_data: Encrypted bytes
            
        Returns:
            Decrypted bytes
        """
        if not self._cipher:
            raise EncryptionError("Encryption key not configured")
        
        try:
            return self._cipher.decrypt(encrypted_data)
        except InvalidToken:
            raise EncryptionError("Invalid encryption token or wrong key")
    
    def decrypt_to_string(self, encrypted_data: bytes) -> str:
        """Decrypt and return as string"""
        return self.decrypt(encrypted_data).decode("utf-8")
    
    def decrypt_to_dict(self, encrypted_data: bytes) -> Dict:
        """Decrypt and return as dictionary"""
        decrypted = self.decrypt(encrypted_data)
        return json.loads(decrypted.decode("utf-8"))
    
    def encrypt_to_base64(self, data: Union[str, bytes, Dict]) -> str:
        """Encrypt and return as base64 string (for storage/transport)"""
        encrypted = self.encrypt(data)
        return base64.urlsafe_b64encode(encrypted).decode("utf-8")
    
    def decrypt_from_base64(self, b64_data: str) -> bytes:
        """Decrypt from base64 string"""
        encrypted = base64.urlsafe_b64decode(b64_data.encode("utf-8"))
        return self.decrypt(encrypted)
    
    def generate_hash(self, data: Union[str, bytes, Dict]) -> str:
        """Generate SHA-256 hash of data (for verification)"""
        if isinstance(data, dict):
            data = json.dumps(data, sort_keys=True)
        if isinstance(data, str):
            data = data.encode("utf-8")
        
        return hashlib.sha256(data).hexdigest()
    
    def rotate_key(self, old_key: str, new_key: str, data: bytes) -> bytes:
        """
        Rotate encryption key for data
        
        Args:
            old_key: Current encryption key
            new_key: New encryption key
            data: Data encrypted with old key
            
        Returns:
            Data encrypted with new key
        """
        # Create cipher with old key
        old_key_bytes = hashlib.sha256(old_key.encode()).digest()
        old_cipher = Fernet(base64.urlsafe_b64encode(old_key_bytes))
        
        # Decrypt with old key
        decrypted = old_cipher.decrypt(data)
        
        # Create cipher with new key
        new_key_bytes = hashlib.sha256(new_key.encode()).digest()
        new_cipher = Fernet(base64.urlsafe_b64encode(new_key_bytes))
        
        # Encrypt with new key
        return new_cipher.encrypt(decrypted)


def derive_key_from_password(password: str, salt: Optional[bytes] = None) -> tuple:
    """
    Derive encryption key from password using PBKDF2
    
    Args:
        password: Password to derive key from
        salt: Optional salt (generates random if not provided)
        
    Returns:
        Tuple of (derived_key, salt)
    """
    if salt is None:
        salt = os.urandom(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key, salt


def generate_encryption_key() -> str:
    """Generate a new random encryption key"""
    return Fernet.generate_key().decode("utf-8")


# Singleton instances for different purposes
_encryption_service: Optional[EncryptionService] = None
_robot_encryption_service: Optional[EncryptionService] = None


def get_encryption_service() -> EncryptionService:
    """Get the main encryption service instance"""
    global _encryption_service
    
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    
    return _encryption_service


def get_robot_encryption_service() -> EncryptionService:
    """Get the robot configuration encryption service"""
    global _robot_encryption_service
    
    if _robot_encryption_service is None:
        key = os.getenv("ROBOT_MASTER_KEY") or os.getenv("STRATEGY_ENCRYPTION_KEY")
        _robot_encryption_service = EncryptionService(key)
    
    return _robot_encryption_service


# Convenience functions
def encrypt_strategy_weights(weights: Dict) -> bytes:
    """Encrypt strategy weights"""
    service = get_encryption_service()
    return service.encrypt(weights)


def decrypt_strategy_weights(encrypted: bytes) -> Dict:
    """Decrypt strategy weights"""
    service = get_encryption_service()
    return service.decrypt_to_dict(encrypted)


def encrypt_robot_config(config: Dict, user_id: str) -> bytes:
    """
    Encrypt robot configuration with user watermark
    
    Args:
        config: Configuration to encrypt
        user_id: User ID for watermark
        
    Returns:
        Encrypted configuration
    """
    import time
    
    service = get_robot_encryption_service()
    
    # Add watermark
    config_copy = config.copy()
    config_copy["_watermark"] = f"user_{user_id}_{int(time.time())}"
    config_copy["_hash"] = service.generate_hash(config)
    
    return service.encrypt(config_copy)


def decrypt_robot_config(encrypted: bytes) -> Optional[Dict]:
    """
    Decrypt robot configuration and verify integrity
    
    Returns None if verification fails
    """
    service = get_robot_encryption_service()
    
    try:
        config = service.decrypt_to_dict(encrypted)
        
        # Verify hash
        stored_hash = config.pop("_hash", None)
        watermark = config.pop("_watermark", None)
        
        if stored_hash and service.generate_hash(config) != stored_hash:
            logger.warning(f"Config integrity check failed for {watermark}")
            return None
        
        return config
        
    except Exception as e:
        logger.error(f"Failed to decrypt robot config: {e}")
        return None

