"""
Two-Factor Authentication (TOTP) Service
Implements RFC 6238 TOTP for secure 2FA
"""
import pyotp
import qrcode
import base64
import secrets
import hashlib
from io import BytesIO
from typing import Optional, Tuple, List
from datetime import datetime, timezone
from shared.database import get_db_connection
from shared.encryption import EncryptionService
from shared.logger import get_logger

logger = get_logger(__name__)

class TOTPService:
    """Service for managing TOTP-based 2FA"""
    
    BACKUP_CODE_COUNT = 10
    BACKUP_CODE_LENGTH = 8
    ISSUER_NAME = "RobotTraderHub"
    
    def __init__(self):
        self.encryption = EncryptionService()
    
    def generate_secret(self) -> str:
        """Generate a new TOTP secret"""
        return pyotp.random_base32()
    
    def encrypt_secret(self, secret: str) -> str:
        """Encrypt TOTP secret for storage"""
        return self.encryption.encrypt(secret)
    
    def decrypt_secret(self, encrypted_secret: str) -> str:
        """Decrypt stored TOTP secret"""
        return self.encryption.decrypt(encrypted_secret)
    
    def generate_totp(self, secret: str) -> str:
        """Generate current TOTP code"""
        totp = pyotp.TOTP(secret)
        return totp.now()
    
    def verify_totp(self, secret: str, code: str, window: int = 1) -> bool:
        """
        Verify a TOTP code
        Args:
            secret: The TOTP secret
            code: The code to verify
            window: Number of time steps to check before/after current time
        """
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=window)
    
    def generate_provisioning_uri(self, secret: str, user_email: str) -> str:
        """Generate the provisioning URI for authenticator apps"""
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=user_email,
            issuer_name=self.ISSUER_NAME
        )
    
    def generate_qr_code(self, provisioning_uri: str) -> str:
        """Generate QR code as base64 image"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    def generate_backup_codes(self) -> Tuple[List[str], List[str]]:
        """
        Generate backup recovery codes
        Returns: (plain_codes, hashed_codes)
        """
        plain_codes = []
        hashed_codes = []
        
        for _ in range(self.BACKUP_CODE_COUNT):
            code = secrets.token_hex(self.BACKUP_CODE_LENGTH // 2).upper()
            # Format: XXXX-XXXX
            formatted = f"{code[:4]}-{code[4:]}"
            plain_codes.append(formatted)
            hashed_codes.append(self._hash_code(formatted))
        
        return plain_codes, hashed_codes
    
    def _hash_code(self, code: str) -> str:
        """Hash a backup code for storage"""
        return hashlib.sha256(code.encode()).hexdigest()
    
    def verify_backup_code(self, user_id: str, code: str) -> bool:
        """Verify and consume a backup code"""
        code_hash = self._hash_code(code.upper().replace("-", ""))
        
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Check if code exists and is unused
                cur.execute("""
                    SELECT id FROM totp_recovery_codes
                    WHERE user_id = %s AND code_hash = %s AND used_at IS NULL
                """, (user_id, code_hash))
                
                result = cur.fetchone()
                if not result:
                    return False
                
                # Mark as used
                cur.execute("""
                    UPDATE totp_recovery_codes
                    SET used_at = NOW()
                    WHERE id = %s
                """, (result['id'],))
                
                conn.commit()
                return True
    
    async def setup_2fa(self, user_id: str, user_email: str) -> dict:
        """
        Initialize 2FA setup for a user
        Returns setup data including QR code and backup codes
        """
        # Generate new secret
        secret = self.generate_secret()
        encrypted_secret = self.encrypt_secret(secret)
        
        # Generate provisioning URI and QR code
        uri = self.generate_provisioning_uri(secret, user_email)
        qr_code = self.generate_qr_code(uri)
        
        # Generate backup codes
        plain_codes, hashed_codes = self.generate_backup_codes()
        
        # Store secret temporarily (not enabled yet)
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE users
                    SET totp_secret = %s, totp_enabled = FALSE
                    WHERE id = %s
                """, (encrypted_secret, user_id))
                conn.commit()
        
        logger.info(f"2FA setup initiated for user {user_id}")
        
        return {
            "secret": secret,  # Show only during setup
            "qr_code": qr_code,
            "backup_codes": plain_codes,
            "provisioning_uri": uri
        }
    
    async def verify_and_enable_2fa(
        self, 
        user_id: str, 
        code: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> bool:
        """
        Verify the first TOTP code and enable 2FA
        """
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Get the pending secret
                cur.execute("""
                    SELECT totp_secret, totp_enabled FROM users WHERE id = %s
                """, (user_id,))
                
                result = cur.fetchone()
                if not result or not result['totp_secret']:
                    raise ValueError("2FA setup not initiated")
                
                if result['totp_enabled']:
                    raise ValueError("2FA is already enabled")
                
                # Decrypt and verify
                secret = self.decrypt_secret(result['totp_secret'])
                
                if not self.verify_totp(secret, code):
                    self._log_2fa_action(user_id, 'failed', ip_address, user_agent)
                    return False
                
                # Generate backup codes
                plain_codes, hashed_codes = self.generate_backup_codes()
                
                # Enable 2FA
                cur.execute("""
                    UPDATE users
                    SET totp_enabled = TRUE,
                        totp_enabled_at = NOW(),
                        totp_backup_codes = %s
                    WHERE id = %s
                """, (hashed_codes, user_id))
                
                # Store backup codes in separate table
                for code_hash in hashed_codes:
                    cur.execute("""
                        INSERT INTO totp_recovery_codes (user_id, code_hash)
                        VALUES (%s, %s)
                    """, (user_id, code_hash))
                
                conn.commit()
                
                self._log_2fa_action(user_id, 'enabled', ip_address, user_agent)
                logger.info(f"2FA enabled for user {user_id}")
                
                return True
    
    async def verify_2fa_login(
        self,
        user_id: str,
        code: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> bool:
        """
        Verify TOTP code during login
        """
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT totp_secret, totp_enabled FROM users WHERE id = %s
                """, (user_id,))
                
                result = cur.fetchone()
                if not result or not result['totp_enabled']:
                    return True  # 2FA not enabled, skip verification
                
                secret = self.decrypt_secret(result['totp_secret'])
                
                # Try TOTP code first
                if self.verify_totp(secret, code):
                    cur.execute("""
                        UPDATE users SET totp_last_used_at = NOW() WHERE id = %s
                    """, (user_id,))
                    conn.commit()
                    
                    self._log_2fa_action(user_id, 'verified', ip_address, user_agent)
                    return True
                
                # Try backup code
                if self.verify_backup_code(user_id, code):
                    self._log_2fa_action(user_id, 'recovery_used', ip_address, user_agent)
                    logger.warning(f"Backup code used for user {user_id}")
                    return True
                
                self._log_2fa_action(user_id, 'failed', ip_address, user_agent)
                return False
    
    async def disable_2fa(
        self,
        user_id: str,
        code: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> bool:
        """
        Disable 2FA (requires valid TOTP code)
        """
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT totp_secret, totp_enabled FROM users WHERE id = %s
                """, (user_id,))
                
                result = cur.fetchone()
                if not result or not result['totp_enabled']:
                    raise ValueError("2FA is not enabled")
                
                secret = self.decrypt_secret(result['totp_secret'])
                
                if not self.verify_totp(secret, code):
                    self._log_2fa_action(user_id, 'failed', ip_address, user_agent)
                    return False
                
                # Disable 2FA
                cur.execute("""
                    UPDATE users
                    SET totp_secret = NULL,
                        totp_enabled = FALSE,
                        totp_enabled_at = NULL,
                        totp_backup_codes = NULL
                    WHERE id = %s
                """, (user_id,))
                
                # Remove backup codes
                cur.execute("""
                    DELETE FROM totp_recovery_codes WHERE user_id = %s
                """, (user_id,))
                
                conn.commit()
                
                self._log_2fa_action(user_id, 'disabled', ip_address, user_agent)
                logger.info(f"2FA disabled for user {user_id}")
                
                return True
    
    async def regenerate_backup_codes(
        self,
        user_id: str,
        code: str,
        ip_address: str = None,
        user_agent: str = None
    ) -> Optional[List[str]]:
        """
        Regenerate backup codes (requires valid TOTP code)
        """
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT totp_secret, totp_enabled FROM users WHERE id = %s
                """, (user_id,))
                
                result = cur.fetchone()
                if not result or not result['totp_enabled']:
                    raise ValueError("2FA is not enabled")
                
                secret = self.decrypt_secret(result['totp_secret'])
                
                if not self.verify_totp(secret, code):
                    return None
                
                # Generate new backup codes
                plain_codes, hashed_codes = self.generate_backup_codes()
                
                # Remove old codes
                cur.execute("""
                    DELETE FROM totp_recovery_codes WHERE user_id = %s
                """, (user_id,))
                
                # Store new codes
                cur.execute("""
                    UPDATE users SET totp_backup_codes = %s WHERE id = %s
                """, (hashed_codes, user_id))
                
                for code_hash in hashed_codes:
                    cur.execute("""
                        INSERT INTO totp_recovery_codes (user_id, code_hash)
                        VALUES (%s, %s)
                    """, (user_id, code_hash))
                
                conn.commit()
                
                logger.info(f"Backup codes regenerated for user {user_id}")
                return plain_codes
    
    def _log_2fa_action(
        self,
        user_id: str,
        action: str,
        ip_address: str = None,
        user_agent: str = None
    ):
        """Log 2FA action for audit"""
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO totp_audit_log (user_id, action, ip_address, user_agent)
                        VALUES (%s, %s, %s, %s)
                    """, (user_id, action, ip_address, user_agent))
                    conn.commit()
        except Exception as e:
            logger.error(f"Failed to log 2FA action: {e}")
    
    async def get_2fa_status(self, user_id: str) -> dict:
        """Get 2FA status for a user"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT totp_enabled, totp_enabled_at, totp_last_used_at
                    FROM users WHERE id = %s
                """, (user_id,))
                
                result = cur.fetchone()
                if not result:
                    return {"enabled": False}
                
                # Count remaining backup codes
                cur.execute("""
                    SELECT COUNT(*) as remaining
                    FROM totp_recovery_codes
                    WHERE user_id = %s AND used_at IS NULL
                """, (user_id,))
                
                codes_result = cur.fetchone()
                
                return {
                    "enabled": result['totp_enabled'],
                    "enabled_at": result['totp_enabled_at'].isoformat() if result['totp_enabled_at'] else None,
                    "last_used_at": result['totp_last_used_at'].isoformat() if result['totp_last_used_at'] else None,
                    "backup_codes_remaining": codes_result['remaining'] if codes_result else 0
                }


# Create singleton instance
totp_service = TOTPService()

