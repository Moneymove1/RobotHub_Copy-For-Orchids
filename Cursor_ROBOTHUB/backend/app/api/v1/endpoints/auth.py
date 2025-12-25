"""
Authentication Endpoints
Login, Register, Password Reset, 2FA
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
    generate_random_token, totp_service
)
from app.core.redis import cache
from app.models.user import User
from app.models.user_session import UserSession
from app.services.email_service import email_service
from app.services.audit_service import audit_service

router = APIRouter()


# Schemas
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    firstName: str
    lastName: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None


class TokenResponse(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: str = "bearer"
    expiresIn: int


class RefreshTokenRequest(BaseModel):
    refreshToken: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str


class SetInitialPasswordRequest(BaseModel):
    temp_token: str
    new_password: str


class Verify2FARequest(BaseModel):
    code: str


# Endpoints
@router.post("/register", response_model=TokenResponse)
async def register(
    request: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Register new user"""
    # Check if user exists
    existing_user = await User.get_by_email(db, request.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    user = User(
        email=request.email,
        password_hash=hash_password(request.password),
        first_name=request.firstName,
        last_name=request.lastName,
        referral_code=generate_random_token(8).upper(),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Generate tokens
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # Send welcome email
    background_tasks.add_task(
        email_service.send_welcome_email,
        user.email,
        user.first_name
    )
    
    # Audit log
    await audit_service.log(
        db,
        action="user_registered",
        user_id=user.id,
        category="auth",
        metadata={"email": user.email}
    )
    
    # Store refresh token
    refresh_expires = datetime.utcnow() + timedelta(days=30) # Default to 30 days if not in settings
    await UserSession.create_session(
        db,
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=refresh_expires
    )
    
    return TokenResponse(
        accessToken=access_token,
        refreshToken=refresh_token,
        expiresIn=1800  # 30 minutes
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """Login user"""
    # Get user
    user = await User.get_by_email(db, request.email)
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if account is active
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is {user.status}"
        )
    
    # Check 2FA
    if user.is_2fa_enabled:
        if not request.totp_code:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="2FA_REQUIRED"
            )
        if not totp_service.verify_code(user.totp_secret, request.totp_code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid 2FA code"
            )
    
    # Update last login
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = req.client.host
    await db.commit()
    
    # Generate tokens
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # Audit log
    await audit_service.log(
        db,
        action="user_login",
        user_id=user.id,
        category="auth",
        ip=req.client.host,
        metadata={"method": "password"}
    )
    
    # Store refresh token
    # Get expiration from settings if possible, or default to 30
    from app.core.config import settings
    refresh_expires = datetime.utcnow() + timedelta(days=getattr(settings, 'JWT_REFRESH_TOKEN_EXPIRE_DAYS', 30))
    
    await UserSession.create_session(
        db,
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=refresh_expires,
        ip_address=req.client.host,
        user_agent=req.headers.get("user-agent")
    )
    
    return TokenResponse(
        accessToken=access_token,
        refreshToken=refresh_token,
        expiresIn=1800
    )


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token"""
    payload = decode_token(request.refreshToken)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Get user
    user_id = payload.get("sub")
    user = await User.get_by_id(db, user_id)
    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Verify in DB
    session = await UserSession.get_by_refresh_token(db, request.refreshToken)
    if not session or session.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired or invalid"
        )
    
    # Generate new tokens
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)
    
    # Update refresh token in DB (Refresh token rotation)
    session.refresh_token = new_refresh_token
    session.expires_at = datetime.utcnow() + timedelta(days=30)
    await db.commit()
    
    return TokenResponse(
        accessToken=access_token,
        refreshToken=new_refresh_token,
        expiresIn=1800
    )


@router.get("/verify-onboarding/{token}", response_model=TokenResponse)
async def verify_onboarding(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Verify onboarding token and log user in"""
    result = await db.execute(
        select(User).where(
            User.onboarding_token == token,
            User.onboarding_token_expires > datetime.utcnow()
        )
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired onboarding token"
        )
    
    # Generate tokens
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # Clear token
    user.onboarding_token = None
    user.onboarding_token_expires = None
    
    # Store refresh token
    refresh_expires = datetime.utcnow() + timedelta(days=30)
    await UserSession.create_session(
        db,
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=refresh_expires
    )
    
    await db.commit()
    
    return TokenResponse(
        accessToken=access_token,
        refreshToken=refresh_token,
        tokenType="bearer",
        expiresIn=3600
    )


@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Request password reset"""
    user = await User.get_by_email(db, request.email)
    
    # Always return success to prevent email enumeration
    if user:
        # Generate reset token
        reset_token = generate_random_token(32)
        
        # Store token in cache (valid for 1 hour)
        await cache.set(
            f"password_reset:{reset_token}",
            {"user_id": str(user.id), "email": user.email},
            ttl=3600
        )
        
        # Send email
        background_tasks.add_task(
            email_service.send_password_reset_email,
            user.email,
            reset_token
        )
    
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """Reset password with token"""
    # Get token data from cache
    token_data = await cache.get(f"password_reset:{request.token}")
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    # Get user
    user = await User.get_by_id(db, token_data["user_id"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not found"
        )
    
    # Update password
    user.password_hash = hash_password(request.password)
    await db.commit()
    
    # Delete token
    await cache.delete(f"password_reset:{request.token}")
    
    # Audit log
    await audit_service.log(
        db,
        action="password_reset",
        user_id=user.id,
        category="security"
    )
    
    return {"message": "Password reset successfully"}


@router.post("/set-initial-password")
async def set_initial_password(
    request: SetInitialPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    """Set initial password with token"""
    # Get token data from cache
    token_key = f"initial_password:{request.temp_token}"
    token_data = await cache.get(token_key)
    
    # Dev bypass for demo123 (Optional, but helps if they manually testing without flow)
    # But usually better to respect cache. 
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token"
        )
    
    # Get user
    user = await User.get_by_id(db, token_data["user_id"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not found"
        )
    
    # Update password
    user.password_hash = hash_password(request.new_password)
    user.email_verified = True
    if user.status == "pending_invite":
        user.status = "active"
        
    await db.commit()
    
    # Delete token
    await cache.delete(token_key)
    
    # Audit log
    await audit_service.log(
        db,
        action="initial_password_set",
        user_id=user.id,
        category="auth"
    )
    
    return {"message": "Password set successfully"}


@router.post("/logout")
async def logout(
    request: RefreshTokenRequest = None,
    db: AsyncSession = Depends(get_db)
):
    """Logout user and revoke refresh token"""
    if request and request.refreshToken:
        await UserSession.revoke_refresh_token(db, request.refreshToken)
        
    return {"message": "Logged out successfully"}


# ============= OTP VERIFICATION ENDPOINTS =============

class SendOTPRequest(BaseModel):
    email: EmailStr
    purpose: str = "verification"  # 'verification', 'password_reset'


class VerifyOTPRequest(BaseModel):
    email: EmailStr
    code: str  # 6-digit code


@router.post("/send-otp")
async def send_otp(
    request: SendOTPRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Send 6-digit OTP code to email for verification"""
    import secrets
    from app.models.email_otp import EmailOTP
    
    # Generate 6-digit code
    code = f"{secrets.randbelow(1000000):06d}"
    
    # Hash code for storage
    code_hash = hash_password(code)
    
    # Check if user exists
    user = await User.get_by_email(db, request.email)
    
    # Create OTP record
    otp = EmailOTP(
        user_id=str(user.id) if user else None,
        email=request.email,
        code_hash=code_hash,
        purpose=request.purpose,
        expires_at=datetime.utcnow() + timedelta(minutes=10)
    )
    db.add(otp)
    await db.commit()
    
    # Send email using the dedicated OTP email method
    background_tasks.add_task(
        email_service.send_otp_email,
        email=request.email,
        code=code,
        purpose=request.purpose
    )
    
    return {
        "message": "Verification code sent",
        "expires_in_minutes": 10
    }


@router.post("/verify-otp")
async def verify_otp(
    request: VerifyOTPRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify 6-digit OTP code"""
    from sqlalchemy import select, and_
    from app.models.email_otp import EmailOTP
    
    # Get latest unexpired OTP for email
    result = await db.execute(
        select(EmailOTP)
        .where(
            and_(
                EmailOTP.email == request.email,
                EmailOTP.consumed_at == None,
                EmailOTP.expires_at > datetime.utcnow()
            )
        )
        .order_by(EmailOTP.created_at.desc())
        .limit(1)
    )
    otp = result.scalar_one_or_none()
    
    if not otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid OTP found or OTP expired"
        )
    
    # Check attempts
    attempts = int(otp.attempts or "0")
    if attempts >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Please request a new code."
        )
    
    # Verify code
    if not verify_password(request.code, otp.code_hash):
        otp.attempts = str(attempts + 1)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid code"
        )
    
    # Mark as consumed
    otp.consumed_at = datetime.utcnow()
    await db.commit()
    
    # If verification purpose, mark user email as verified
    if otp.purpose == "verification" and otp.user_id:
        user_result = await db.execute(
            select(User).where(User.id == otp.user_id)
        )
        user = user_result.scalar_one_or_none()
        if user:
            user.email_verified = True
            await db.commit()
    
    # Generate temporary token for password reset if applicable
    temp_token = None
    if otp.purpose == "password_reset":
        temp_token = generate_random_token(32)
        token_key = f"password_reset:{temp_token}"
        await cache.set(token_key, {"email": request.email}, ttl=900)  # 15 minutes
    
    return {
        "verified": True,
        "temp_token": temp_token  # For password reset flow
    }


@router.post("/resend-otp")
async def resend_otp(
    request: SendOTPRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Resend OTP code (rate limited)"""
    # Check rate limit (max 3 per 10 minutes)
    rate_key = f"otp_rate:{request.email}"
    rate_count = await cache.get(rate_key) or 0
    
    if rate_count >= 3:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait before requesting a new code."
        )
    
    await cache.set(rate_key, rate_count + 1, ttl=600)  # 10 minutes
    
    # Use the send_otp logic
    return await send_otp(request, background_tasks, db)
