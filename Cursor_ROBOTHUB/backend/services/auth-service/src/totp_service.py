"""
TOTP (Time-based One-Time Password) Service for 2FA
Implements RFC 6238 TOTP using pyotp
"""

import os
import pyotp
import qrcode
import base64
from io import BytesIO
from typing import Optional, Tuple
from datetime import datetime
from pydantic import BaseModel


class TOTPSetupResponse(BaseModel):
    secret: str
    qr_code_base64: str
    backup_codes: list[str]


class TOTPVerifyResponse(BaseModel):
    valid: bool
    message: str


class TOTPService:
    """Service for managing TOTP-based 2FA"""
    
    ISSUER_NAME = os.getenv("TOTP_ISSUER_NAME", "RobotTraderHub")
    BACKUP_CODES_COUNT = 10
    
    @staticmethod
    def generate_secret() -> str:
        """Generate a new TOTP secret"""
        return pyotp.random_base32()
    
    @staticmethod
    def generate_backup_codes(count: int = 10) -> list[str]:
        """Generate backup codes for account recovery"""
        import secrets
        return [secrets.token_hex(4).upper() for _ in range(count)]
    
    @classmethod
    def setup_totp(cls, user_email: str) -> TOTPSetupResponse:
        """
        Set up TOTP for a user.
        Returns the secret, QR code, and backup codes.
        """
        # Generate secret
        secret = cls.generate_secret()
        
        # Create TOTP object
        totp = pyotp.TOTP(secret)
        
        # Generate provisioning URI for QR code
        provisioning_uri = totp.provisioning_uri(
            name=user_email,
            issuer_name=cls.ISSUER_NAME
        )
        
        # Generate QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        # Convert to base64 image
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # Generate backup codes
        backup_codes = cls.generate_backup_codes(cls.BACKUP_CODES_COUNT)
        
        return TOTPSetupResponse(
            secret=secret,
            qr_code_base64=f"data:image/png;base64,{qr_code_base64}",
            backup_codes=backup_codes
        )
    
    @staticmethod
    def verify_totp(secret: str, code: str) -> bool:
        """
        Verify a TOTP code.
        Allows for 1 interval tolerance (30 seconds before/after).
        """
        if not secret or not code:
            return False
        
        # Clean the code (remove spaces)
        code = code.replace(" ", "").strip()
        
        # Verify length
        if len(code) != 6:
            return False
        
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    
    @staticmethod
    def verify_backup_code(stored_codes: list[str], provided_code: str) -> Tuple[bool, Optional[str]]:
        """
        Verify a backup code.
        Returns (is_valid, used_code).
        The used code should be removed from storage after successful verification.
        """
        provided_code = provided_code.replace(" ", "").strip().upper()
        
        for code in stored_codes:
            if code.upper() == provided_code:
                return True, code
        
        return False, None
    
    @staticmethod
    def get_current_code(secret: str) -> str:
        """Get the current TOTP code (for testing/debugging only)"""
        totp = pyotp.TOTP(secret)
        return totp.now()
    
    @staticmethod
    def get_time_remaining() -> int:
        """Get seconds remaining until current code expires"""
        import time
        return 30 - (int(time.time()) % 30)


# Database models for storing 2FA data
TOTP_TABLE_SCHEMA = """
-- 2FA TOTP Storage
CREATE TABLE IF NOT EXISTS user_totp (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    secret VARCHAR(32) NOT NULL,
    is_enabled BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);

-- Backup Codes
CREATE TABLE IF NOT EXISTS user_backup_codes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash VARCHAR(64) NOT NULL,
    used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_totp_user_id ON user_totp(user_id);
CREATE INDEX IF NOT EXISTS idx_user_backup_codes_user_id ON user_backup_codes(user_id);
"""


# FastAPI Routes for 2FA
from fastapi import APIRouter, HTTPException, Depends
import hashlib

router = APIRouter(prefix="/api/auth/2fa", tags=["2FA"])


class Enable2FARequest(BaseModel):
    verification_code: str


class Verify2FARequest(BaseModel):
    code: str


class Disable2FARequest(BaseModel):
    password: str
    code: str


@router.post("/setup")
async def setup_2fa(current_user: dict):
    """
    Initialize 2FA setup.
    Returns QR code and backup codes.
    User must verify with a code before 2FA is fully enabled.
    """
    from database import get_db_connection
    
    conn = await get_db_connection()
    try:
        # Check if already enabled
        existing = await conn.fetchrow(
            "SELECT * FROM user_totp WHERE user_id = $1",
            current_user["id"]
        )
        
        if existing and existing["is_enabled"]:
            raise HTTPException(status_code=400, detail="2FA is already enabled")
        
        # Generate setup data
        setup_data = TOTPService.setup_totp(current_user["email"])
        
        # Store secret (not enabled yet)
        if existing:
            await conn.execute(
                "UPDATE user_totp SET secret = $1, is_enabled = FALSE, updated_at = NOW() WHERE user_id = $2",
                setup_data.secret, current_user["id"]
            )
        else:
            await conn.execute(
                "INSERT INTO user_totp (user_id, secret, is_enabled) VALUES ($1, $2, FALSE)",
                current_user["id"], setup_data.secret
            )
        
        # Store hashed backup codes
        await conn.execute(
            "DELETE FROM user_backup_codes WHERE user_id = $1",
            current_user["id"]
        )
        
        for code in setup_data.backup_codes:
            code_hash = hashlib.sha256(code.encode()).hexdigest()
            await conn.execute(
                "INSERT INTO user_backup_codes (user_id, code_hash) VALUES ($1, $2)",
                current_user["id"], code_hash
            )
        
        return {
            "qr_code": setup_data.qr_code_base64,
            "backup_codes": setup_data.backup_codes,
            "message": "Scan the QR code with your authenticator app, then verify with a code"
        }
    finally:
        await conn.close()


@router.post("/enable")
async def enable_2fa(request: Enable2FARequest, current_user: dict):
    """
    Verify and enable 2FA.
    Requires a valid TOTP code from the authenticator app.
    """
    from database import get_db_connection
    
    conn = await get_db_connection()
    try:
        # Get stored secret
        totp_data = await conn.fetchrow(
            "SELECT * FROM user_totp WHERE user_id = $1",
            current_user["id"]
        )
        
        if not totp_data:
            raise HTTPException(status_code=400, detail="Please set up 2FA first")
        
        if totp_data["is_enabled"]:
            raise HTTPException(status_code=400, detail="2FA is already enabled")
        
        # Verify the code
        if not TOTPService.verify_totp(totp_data["secret"], request.verification_code):
            raise HTTPException(status_code=400, detail="Invalid verification code")
        
        # Enable 2FA
        await conn.execute(
            "UPDATE user_totp SET is_enabled = TRUE, verified_at = NOW(), updated_at = NOW() WHERE user_id = $1",
            current_user["id"]
        )
        
        return {"message": "2FA has been enabled successfully"}
    finally:
        await conn.close()


@router.post("/verify")
async def verify_2fa(request: Verify2FARequest, user_id: str):
    """
    Verify a 2FA code during login.
    Accepts either TOTP code or backup code.
    """
    from database import get_db_connection
    
    conn = await get_db_connection()
    try:
        # Get TOTP data
        totp_data = await conn.fetchrow(
            "SELECT * FROM user_totp WHERE user_id = $1 AND is_enabled = TRUE",
            user_id
        )
        
        if not totp_data:
            raise HTTPException(status_code=400, detail="2FA is not enabled")
        
        code = request.code.replace(" ", "").strip()
        
        # Try TOTP verification first
        if len(code) == 6 and TOTPService.verify_totp(totp_data["secret"], code):
            return TOTPVerifyResponse(valid=True, message="2FA verification successful")
        
        # Try backup code
        if len(code) == 8:
            code_hash = hashlib.sha256(code.upper().encode()).hexdigest()
            backup_code = await conn.fetchrow(
                "SELECT * FROM user_backup_codes WHERE user_id = $1 AND code_hash = $2 AND used_at IS NULL",
                user_id, code_hash
            )
            
            if backup_code:
                # Mark backup code as used
                await conn.execute(
                    "UPDATE user_backup_codes SET used_at = NOW() WHERE id = $1",
                    backup_code["id"]
                )
                return TOTPVerifyResponse(valid=True, message="Backup code verified. Please set up a new authenticator.")
        
        return TOTPVerifyResponse(valid=False, message="Invalid 2FA code")
    finally:
        await conn.close()


@router.post("/disable")
async def disable_2fa(request: Disable2FARequest, current_user: dict):
    """
    Disable 2FA for the user.
    Requires password and current 2FA code for security.
    """
    from database import get_db_connection
    import bcrypt
    
    conn = await get_db_connection()
    try:
        # Verify password
        user = await conn.fetchrow(
            "SELECT password_hash FROM users WHERE id = $1",
            current_user["id"]
        )
        
        if not user or not bcrypt.checkpw(request.password.encode(), user["password_hash"].encode()):
            raise HTTPException(status_code=400, detail="Invalid password")
        
        # Verify 2FA code
        totp_data = await conn.fetchrow(
            "SELECT * FROM user_totp WHERE user_id = $1 AND is_enabled = TRUE",
            current_user["id"]
        )
        
        if not totp_data:
            raise HTTPException(status_code=400, detail="2FA is not enabled")
        
        if not TOTPService.verify_totp(totp_data["secret"], request.code):
            raise HTTPException(status_code=400, detail="Invalid 2FA code")
        
        # Disable 2FA
        await conn.execute(
            "UPDATE user_totp SET is_enabled = FALSE, updated_at = NOW() WHERE user_id = $1",
            current_user["id"]
        )
        
        # Remove backup codes
        await conn.execute(
            "DELETE FROM user_backup_codes WHERE user_id = $1",
            current_user["id"]
        )
        
        return {"message": "2FA has been disabled"}
    finally:
        await conn.close()


@router.get("/status")
async def get_2fa_status(current_user: dict):
    """Get 2FA status for the current user"""
    from database import get_db_connection
    
    conn = await get_db_connection()
    try:
        totp_data = await conn.fetchrow(
            "SELECT is_enabled, verified_at FROM user_totp WHERE user_id = $1",
            current_user["id"]
        )
        
        backup_count = await conn.fetchval(
            "SELECT COUNT(*) FROM user_backup_codes WHERE user_id = $1 AND used_at IS NULL",
            current_user["id"]
        )
        
        return {
            "enabled": totp_data["is_enabled"] if totp_data else False,
            "verified_at": totp_data["verified_at"] if totp_data else None,
            "backup_codes_remaining": backup_count or 0
        }
    finally:
        await conn.close()


@router.post("/regenerate-backup-codes")
async def regenerate_backup_codes(request: Verify2FARequest, current_user: dict):
    """
    Regenerate backup codes.
    Requires current 2FA code for security.
    """
    from database import get_db_connection
    
    conn = await get_db_connection()
    try:
        # Verify 2FA is enabled
        totp_data = await conn.fetchrow(
            "SELECT * FROM user_totp WHERE user_id = $1 AND is_enabled = TRUE",
            current_user["id"]
        )
        
        if not totp_data:
            raise HTTPException(status_code=400, detail="2FA is not enabled")
        
        # Verify current code
        if not TOTPService.verify_totp(totp_data["secret"], request.code):
            raise HTTPException(status_code=400, detail="Invalid 2FA code")
        
        # Generate new backup codes
        new_codes = TOTPService.generate_backup_codes()
        
        # Remove old codes
        await conn.execute(
            "DELETE FROM user_backup_codes WHERE user_id = $1",
            current_user["id"]
        )
        
        # Store new hashed codes
        for code in new_codes:
            code_hash = hashlib.sha256(code.encode()).hexdigest()
            await conn.execute(
                "INSERT INTO user_backup_codes (user_id, code_hash) VALUES ($1, $2)",
                current_user["id"], code_hash
            )
        
        return {
            "backup_codes": new_codes,
            "message": "New backup codes generated. Save them securely!"
        }
    finally:
        await conn.close()

