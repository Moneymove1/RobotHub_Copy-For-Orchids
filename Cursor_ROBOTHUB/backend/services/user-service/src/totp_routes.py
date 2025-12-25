"""
Two-Factor Authentication API Routes
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from typing import Optional, List
from shared.auth_middleware import get_current_user
from .totp_service import totp_service

router = APIRouter(prefix="/api/auth/2fa", tags=["2FA"])


class Setup2FAResponse(BaseModel):
    secret: str
    qr_code: str
    backup_codes: List[str]
    provisioning_uri: str


class Verify2FARequest(BaseModel):
    code: str


class Status2FAResponse(BaseModel):
    enabled: bool
    enabled_at: Optional[str]
    last_used_at: Optional[str]
    backup_codes_remaining: int


class BackupCodesResponse(BaseModel):
    backup_codes: List[str]


@router.get("/status", response_model=Status2FAResponse)
async def get_2fa_status(current_user: dict = Depends(get_current_user)):
    """Get current 2FA status for the user"""
    try:
        status = await totp_service.get_2fa_status(current_user['id'])
        return Status2FAResponse(**status)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/setup", response_model=Setup2FAResponse)
async def setup_2fa(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Initialize 2FA setup
    Returns QR code and backup codes
    """
    try:
        # Check if already enabled
        current_status = await totp_service.get_2fa_status(current_user['id'])
        if current_status.get('enabled'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="2FA is already enabled"
            )
        
        result = await totp_service.setup_2fa(
            user_id=current_user['id'],
            user_email=current_user['email']
        )
        
        return Setup2FAResponse(**result)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/verify-setup")
async def verify_and_enable_2fa(
    data: Verify2FARequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Verify the TOTP code to complete 2FA setup
    """
    try:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        
        success = await totp_service.verify_and_enable_2fa(
            user_id=current_user['id'],
            code=data.code,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code"
            )
        
        return {"success": True, "message": "2FA enabled successfully"}
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/verify")
async def verify_2fa_login(
    data: Verify2FARequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Verify TOTP code during login
    """
    try:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        
        success = await totp_service.verify_2fa_login(
            user_id=current_user['id'],
            code=data.code,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid 2FA code"
            )
        
        return {"success": True, "message": "2FA verification successful"}
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/disable")
async def disable_2fa(
    data: Verify2FARequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Disable 2FA (requires valid TOTP code)
    """
    try:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        
        success = await totp_service.disable_2fa(
            user_id=current_user['id'],
            code=data.code,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code"
            )
        
        return {"success": True, "message": "2FA disabled successfully"}
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/regenerate-backup-codes", response_model=BackupCodesResponse)
async def regenerate_backup_codes(
    data: Verify2FARequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Regenerate backup codes (requires valid TOTP code)
    """
    try:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        
        codes = await totp_service.regenerate_backup_codes(
            user_id=current_user['id'],
            code=data.code,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        if not codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification code"
            )
        
        return BackupCodesResponse(backup_codes=codes)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Public endpoint for verifying 2FA during login (before full auth)
@router.post("/verify-login")
async def verify_2fa_for_login(
    data: Verify2FARequest,
    request: Request,
    user_id: str  # Passed from login flow
):
    """
    Verify 2FA code during login flow
    Called after password verification but before issuing tokens
    """
    try:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        
        success = await totp_service.verify_2fa_login(
            user_id=user_id,
            code=data.code,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return {"valid": success}
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

