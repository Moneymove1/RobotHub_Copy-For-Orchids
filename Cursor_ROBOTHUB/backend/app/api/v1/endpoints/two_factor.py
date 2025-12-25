"""
Two-Factor Authentication API Endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional
import logging

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.services.two_factor_service import get_two_factor_service
from app.services.audit_service import audit_service

router = APIRouter()
logger = logging.getLogger(__name__)


# Request/Response Models
class Enable2FAResponse(BaseModel):
    secret: str
    qr_code: str
    backup_codes: List[str]


class Verify2FARequest(BaseModel):
    code: str


class Verify2FAResponse(BaseModel):
    success: bool
    message: str


class Disable2FARequest(BaseModel):
    code: str


class BackupCodesResponse(BaseModel):
    backup_codes: List[str]


@router.get("/setup", response_model=Enable2FAResponse)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Initialize 2FA setup - generates secret, QR code, and backup codes
    Does NOT enable 2FA yet - user must verify first
    """
    two_factor = get_two_factor_service()
    
    # Check if 2FA is already enabled
    if current_user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is already enabled for this account"
        )
    
    # Generate new secret
    secret = two_factor.generate_secret()
    
    # Generate QR code
    qr_code = two_factor.generate_qr_code(current_user.email, secret)
    
    # Generate backup codes
    backup_codes = two_factor.generate_backup_codes(10)
    
    # Store secret temporarily (not yet enabled)
    current_user.two_factor_secret = secret
    current_user.two_factor_backup_codes = ",".join(backup_codes)
    await db.commit()
    
    logger.info(f"2FA setup initiated for user {current_user.id}")
    
    return Enable2FAResponse(
        secret=secret,
        qr_code=qr_code,
        backup_codes=backup_codes
    )


@router.post("/verify", response_model=Verify2FAResponse)
async def verify_and_enable_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify the TOTP code and enable 2FA
    This confirms the user has properly configured their authenticator app
    """
    two_factor = get_two_factor_service()
    
    # Check if secret exists
    if not current_user.two_factor_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please start 2FA setup first"
        )
    
    # Check if already enabled
    if current_user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is already enabled"
        )
    
    # Verify the code
    is_valid = two_factor.verify_code(current_user.two_factor_secret, request.code)
    
    if not is_valid:
        logger.warning(f"Invalid 2FA code during setup for user {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code. Please try again."
        )
    
    # Enable 2FA
    current_user.two_factor_enabled = True
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action="2fa_enabled",
        user_id=current_user.id,
        category="security",
        metadata={"method": "totp"}
    )
    
    logger.info(f"2FA enabled for user {current_user.id}")
    
    return Verify2FAResponse(
        success=True,
        message="Two-factor authentication has been enabled successfully"
    )


@router.post("/validate", response_model=Verify2FAResponse)
async def validate_2fa_code(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Validate a 2FA code (used during login or sensitive operations)
    """
    two_factor = get_two_factor_service()
    
    if not current_user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this account"
        )
    
    # Check if code is a backup code
    backup_codes = (current_user.two_factor_backup_codes or "").split(",")
    if request.code in backup_codes:
        # Remove used backup code
        backup_codes.remove(request.code)
        current_user.two_factor_backup_codes = ",".join(backup_codes)
        await db.commit()
        
        logger.info(f"Backup code used by user {current_user.id}")
        
        return Verify2FAResponse(
            success=True,
            message="Backup code accepted"
        )
    
    # Verify TOTP code
    is_valid = two_factor.verify_code(current_user.two_factor_secret, request.code)
    
    if not is_valid:
        return Verify2FAResponse(
            success=False,
            message="Invalid code"
        )
    
    return Verify2FAResponse(
        success=True,
        message="Code verified"
    )


@router.post("/disable", response_model=Verify2FAResponse)
async def disable_2fa(
    request: Disable2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Disable 2FA (requires valid code to confirm)
    """
    two_factor = get_two_factor_service()
    
    if not current_user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled for this account"
        )
    
    # Verify the code
    is_valid = two_factor.verify_code(current_user.two_factor_secret, request.code)
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    # Disable 2FA
    current_user.two_factor_enabled = False
    current_user.two_factor_secret = None
    current_user.two_factor_backup_codes = None
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action="2fa_disabled",
        user_id=current_user.id,
        category="security",
        metadata={}
    )
    
    logger.info(f"2FA disabled for user {current_user.id}")
    
    return Verify2FAResponse(
        success=True,
        message="Two-factor authentication has been disabled"
    )


@router.get("/backup-codes", response_model=BackupCodesResponse)
async def regenerate_backup_codes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate new backup codes (invalidates old ones)
    """
    two_factor = get_two_factor_service()
    
    if not current_user.two_factor_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA must be enabled to generate backup codes"
        )
    
    # Generate new backup codes
    backup_codes = two_factor.generate_backup_codes(10)
    current_user.two_factor_backup_codes = ",".join(backup_codes)
    await db.commit()
    
    # Audit log
    await audit_service.log(
        db,
        action="backup_codes_regenerated",
        user_id=current_user.id,
        category="security",
        metadata={}
    )
    
    logger.info(f"Backup codes regenerated for user {current_user.id}")
    
    return BackupCodesResponse(backup_codes=backup_codes)


@router.get("/status")
async def get_2fa_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get 2FA status for current user
    """
    return {
        "enabled": current_user.two_factor_enabled,
        "has_backup_codes": bool(current_user.two_factor_backup_codes),
        "backup_codes_count": len((current_user.two_factor_backup_codes or "").split(",")) if current_user.two_factor_backup_codes else 0
    }

