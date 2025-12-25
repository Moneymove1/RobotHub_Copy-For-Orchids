"""
User Management Endpoints
Profile, Settings, API Keys, 2FA
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
import uuid

from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password,
    generate_api_key, totp_service, encryption_service
)
from app.api.deps import get_current_user
from app.models.user import User
from app.models.api_key import ApiKey
from app.models.entitlement import Entitlement
from app.services.audit_service import audit_service

router = APIRouter()


# Schemas
class UserProfile(BaseModel):
    id: str
    email: str
    firstName: str
    lastName: str
    phone: Optional[str]
    country: Optional[str]
    avatar: Optional[str]
    role: str
    status: str
    emailVerified: bool
    kycVerified: bool
    is2FAEnabled: bool
    referralCode: str
    createdAt: datetime
    lastLoginAt: Optional[datetime]


class UpdateProfileRequest(BaseModel):
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str


class Enable2FAResponse(BaseModel):
    secret: str
    qrCodeUri: str
    backupCodes: List[str]


class Verify2FARequest(BaseModel):
    code: str


class ApiKeyResponse(BaseModel):
    id: str
    name: str
    keyPrefix: str
    createdAt: datetime
    lastUsedAt: Optional[datetime]


class CreateApiKeyRequest(BaseModel):
    name: str


class CreateApiKeyResponse(BaseModel):
    id: str
    name: str
    key: str  # Only shown once
    createdAt: datetime


class EntitlementResponse(BaseModel):
    scope: str
    expiresAt: datetime


# Endpoints
@router.get("/profile", response_model=UserProfile)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return UserProfile(
        id=str(current_user.id),
        email=current_user.email,
        firstName=current_user.first_name,
        lastName=current_user.last_name,
        phone=current_user.phone,
        country=current_user.country,
        avatar=current_user.avatar_url,
        role=current_user.role,
        status=current_user.status,
        emailVerified=current_user.email_verified,
        kycVerified=current_user.kyc_verified,
        is2FAEnabled=current_user.is_2fa_enabled,
        referralCode=current_user.referral_code,
        createdAt=current_user.created_at,
        lastLoginAt=current_user.last_login_at,
    )


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user (simplified)"""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "firstName": current_user.first_name,
        "lastName": current_user.last_name,
        "role": current_user.role,
        "referralCode": current_user.referral_code,
    }


@router.put("/profile")
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user profile"""
    if request.firstName:
        current_user.first_name = request.firstName
    if request.lastName:
        current_user.last_name = request.lastName
    if request.phone:
        current_user.phone = request.phone
    if request.country:
        current_user.country = request.country
    
    current_user.updated_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "Profile updated successfully"}


@router.put("/password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Change password"""
    if not verify_password(request.currentPassword, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    current_user.password_hash = hash_password(request.newPassword)
    await db.commit()
    
    await audit_service.log(
        db,
        action="password_changed",
        user_id=current_user.id,
        category="security"
    )
    
    return {"message": "Password changed successfully"}


# 2FA Endpoints
@router.post("/2fa/enable", response_model=Enable2FAResponse)
async def enable_2fa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Enable 2FA - Step 1: Get secret and QR code"""
    if current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is already enabled"
        )
    
    # Generate secret
    secret = totp_service.generate_secret()
    qr_uri = totp_service.get_provisioning_uri(secret, current_user.email)
    backup_codes = totp_service.generate_backup_codes()
    
    # Store temporarily (not enabled yet)
    current_user.totp_secret = encryption_service.encrypt(secret)
    current_user.backup_codes = [hash_password(code) for code in backup_codes]
    await db.commit()
    
    return Enable2FAResponse(
        secret=secret,
        qrCodeUri=qr_uri,
        backupCodes=backup_codes
    )


@router.post("/2fa/verify")
async def verify_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Enable 2FA - Step 2: Verify code and enable"""
    if not current_user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA setup not started"
        )
    
    secret = encryption_service.decrypt(current_user.totp_secret)
    if not totp_service.verify_code(secret, request.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    current_user.is_2fa_enabled = True
    await db.commit()
    
    await audit_service.log(
        db,
        action="2fa_enabled",
        user_id=current_user.id,
        category="security"
    )
    
    return {"message": "2FA enabled successfully"}


@router.post("/2fa/disable")
async def disable_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable 2FA"""
    if not current_user.is_2fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA is not enabled"
        )
    
    secret = encryption_service.decrypt(current_user.totp_secret)
    if not totp_service.verify_code(secret, request.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code"
        )
    
    current_user.is_2fa_enabled = False
    current_user.totp_secret = None
    current_user.backup_codes = None
    await db.commit()
    
    await audit_service.log(
        db,
        action="2fa_disabled",
        user_id=current_user.id,
        category="security"
    )
    
    return {"message": "2FA disabled successfully"}


# API Keys
@router.get("/api-keys", response_model=List[ApiKeyResponse])
async def get_api_keys(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's API keys"""
    keys = await ApiKey.get_by_user(db, current_user.id)
    return [
        ApiKeyResponse(
            id=str(key.id),
            name=key.name,
            keyPrefix=key.key_prefix,
            createdAt=key.created_at,
            lastUsedAt=key.last_used_at,
        )
        for key in keys
    ]


@router.post("/api-keys", response_model=CreateApiKeyResponse)
async def create_api_key(
    request: CreateApiKeyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new API key"""
    key, key_hash = generate_api_key()
    
    api_key = ApiKey(
        user_id=current_user.id,
        name=request.name,
        key_hash=key_hash,
        key_prefix=key[:8],
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    
    await audit_service.log(
        db,
        action="api_key_created",
        user_id=current_user.id,
        category="security",
        metadata={"key_name": request.name}
    )
    
    return CreateApiKeyResponse(
        id=str(api_key.id),
        name=api_key.name,
        key=key,  # Only time the full key is returned
        createdAt=api_key.created_at,
    )


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke API key"""
    api_key = await ApiKey.get_by_id(db, key_id)
    if not api_key or api_key.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    await db.delete(api_key)
    await db.commit()
    
    await audit_service.log(
        db,
        action="api_key_revoked",
        user_id=current_user.id,
        category="security",
        metadata={"key_name": api_key.name}
    )
    
    return {"message": "API key revoked"}


# Entitlements
@router.get("/entitlements", response_model=List[EntitlementResponse])
async def get_entitlements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's active entitlements"""
    entitlements = await Entitlement.get_active_by_user(db, current_user.id)
    return [
        EntitlementResponse(
            scope=ent.scope,
            expiresAt=ent.expires_at,
        )
        for ent in entitlements
    ]

