"""
Two-Factor Authentication Service
TOTP-based 2FA with QR code generation
"""
import pyotp
import qrcode
import io
import base64
import secrets
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class TwoFactorService:
    """
    Handles TOTP-based two-factor authentication
    
    Features:
    - Secret key generation
    - QR code generation for authenticator apps
    - Code verification
    - Backup codes generation
    """
    
    ISSUER_NAME = "RobotTraderHub"
    
    def generate_secret(self) -> str:
        """
        Generate a new TOTP secret key
        
        Returns:
            Base32-encoded secret string
        """
        return pyotp.random_base32()
    
    def get_totp_uri(self, email: str, secret: str) -> str:
        """
        Generate TOTP provisioning URI
        
        Args:
            email: User's email address
            secret: Base32-encoded secret
            
        Returns:
            otpauth:// URI string
        """
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=email,
            issuer_name=self.ISSUER_NAME
        )
    
    def generate_qr_code(self, email: str, secret: str) -> str:
        """
        Generate QR code image as base64 string
        
        Args:
            email: User's email address
            secret: Base32-encoded secret
            
        Returns:
            Base64-encoded PNG image
        """
        # Get the provisioning URI
        uri = self.get_totp_uri(email, secret)
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(uri)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    def verify_code(self, secret: str, code: str, valid_window: int = 1) -> bool:
        """
        Verify a TOTP code
        
        Args:
            secret: Base32-encoded secret
            code: 6-digit code from authenticator
            valid_window: Number of 30-second periods to check before/after
            
        Returns:
            True if code is valid
        """
        if not code or not secret:
            return False
            
        try:
            totp = pyotp.TOTP(secret)
            return totp.verify(code, valid_window=valid_window)
        except Exception as e:
            logger.error(f"2FA verification error: {e}")
            return False
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """
        Generate backup codes for account recovery
        
        Args:
            count: Number of backup codes to generate
            
        Returns:
            List of 8-character backup codes
        """
        codes = []
        for _ in range(count):
            # Generate random 8-character code
            code = secrets.token_hex(4).upper()
            # Format as XXXX-XXXX
            formatted = f"{code[:4]}-{code[4:]}"
            codes.append(formatted)
        return codes
    
    def get_current_code(self, secret: str) -> str:
        """
        Get the current valid TOTP code (for testing/debugging)
        
        Args:
            secret: Base32-encoded secret
            
        Returns:
            Current 6-digit code
        """
        totp = pyotp.TOTP(secret)
        return totp.now()
    
    def get_time_remaining(self, secret: str) -> int:
        """
        Get seconds remaining until current code expires
        
        Args:
            secret: Base32-encoded secret
            
        Returns:
            Seconds remaining (0-30)
        """
        totp = pyotp.TOTP(secret)
        import time
        return 30 - (int(time.time()) % 30)


# Create singleton instance
two_factor_service = TwoFactorService()


def get_two_factor_service() -> TwoFactorService:
    """Get the 2FA service instance"""
    return two_factor_service

