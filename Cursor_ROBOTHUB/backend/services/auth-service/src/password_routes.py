"""
Password Management Routes
Handles password reset, temporary passwords, and password changes
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta
import asyncpg
import secrets
import hashlib
import bcrypt
import os
import logging

from backend.shared.middleware import get_current_user

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["password"])

# Database pool (will be injected)
db_pool = None

# Configuration
RESET_TOKEN_EXPIRE_HOURS = int(os.getenv("RESET_TOKEN_EXPIRE_HOURS", "24"))
TEMP_PASSWORD_LENGTH = 12


def set_db_pool(pool):
    global db_pool
    db_pool = pool


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode(), hashed.encode())


def generate_temp_password() -> str:
    """Generate a secure temporary password"""
    # Use a mix of letters, numbers, and special chars
    alphabet = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%"
    return ''.join(secrets.choice(alphabet) for _ in range(TEMP_PASSWORD_LENGTH))


def generate_reset_token() -> str:
    """Generate a secure reset token"""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a token for storage"""
    return hashlib.sha256(token.encode()).hexdigest()


# Request Models
class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class SetInitialPasswordRequest(BaseModel):
    temp_token: str
    new_password: str


# Response Models
class MessageResponse(BaseModel):
    success: bool
    message: str


# Routes
@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks
):
    """
    Request a password reset email.
    Always returns success to prevent email enumeration.
    """
    email = request.email.lower()
    
    async with db_pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT id, email, status FROM users WHERE email = $1",
            email
        )
        
        if not user:
            # Don't reveal if email exists
            logger.info(f"Password reset requested for non-existent email: {email}")
            return MessageResponse(
                success=True,
                message="If an account exists with this email, you will receive a reset link."
            )
        
        if user['status'] == 'deleted':
            return MessageResponse(
                success=True,
                message="If an account exists with this email, you will receive a reset link."
            )
        
        # Generate reset token
        token = generate_reset_token()
        token_hash = hash_token(token)
        expires_at = datetime.utcnow() + timedelta(hours=RESET_TOKEN_EXPIRE_HOURS)
        
        # Invalidate any existing reset tokens
        await conn.execute("""
            UPDATE password_resets 
            SET used_at = NOW()
            WHERE user_id = $1 AND used_at IS NULL
        """, user['id'])
        
        # Create new reset token
        await conn.execute("""
            INSERT INTO password_resets (user_id, token_hash, expires_at)
            VALUES ($1, $2, $3)
        """, user['id'], token_hash, expires_at)
        
        # Queue email sending
        background_tasks.add_task(
            send_password_reset_email,
            email=user['email'],
            token=token
        )
        
        logger.info(f"Password reset token created for user {user['id']}")
        
        return MessageResponse(
            success=True,
            message="If an account exists with this email, you will receive a reset link."
        )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(request: ResetPasswordRequest):
    """Reset password using a valid token"""
    token_hash = hash_token(request.token)
    
    async with db_pool.acquire() as conn:
        # Find valid reset token
        reset = await conn.fetchrow("""
            SELECT pr.id, pr.user_id, pr.expires_at, pr.used_at, u.email
            FROM password_resets pr
            JOIN users u ON u.id = pr.user_id
            WHERE pr.token_hash = $1
        """, token_hash)
        
        if not reset:
            raise HTTPException(status_code=400, detail="Invalid or expired reset token")
        
        if reset['used_at']:
            raise HTTPException(status_code=400, detail="Reset token has already been used")
        
        if reset['expires_at'] < datetime.utcnow():
            raise HTTPException(status_code=400, detail="Reset token has expired")
        
        # Validate new password
        if len(request.new_password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
        
        # Update password
        password_hash = hash_password(request.new_password)
        
        async with conn.transaction():
            await conn.execute("""
                UPDATE users
                SET password_hash = $1, updated_at = NOW()
                WHERE id = $2
            """, password_hash, reset['user_id'])
            
            # Mark token as used
            await conn.execute("""
                UPDATE password_resets
                SET used_at = NOW()
                WHERE id = $1
            """, reset['id'])
            
            # Audit log
            await conn.execute("""
                INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
                VALUES ($1, 'PASSWORD_RESET', 'user', $1, '{}')
            """, reset['user_id'])
        
        logger.info(f"Password reset completed for user {reset['user_id']}")
        
        return MessageResponse(
            success=True,
            message="Password has been reset successfully. You can now log in."
        )


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user)
):
    """Change password for authenticated user"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT password_hash FROM users WHERE id = $1",
            user_id
        )
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Verify current password
        if not verify_password(request.current_password, user['password_hash']):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        # Validate new password
        if len(request.new_password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
        
        if request.new_password == request.current_password:
            raise HTTPException(status_code=400, detail="New password must be different")
        
        # Update password
        password_hash = hash_password(request.new_password)
        
        await conn.execute("""
            UPDATE users
            SET password_hash = $1, updated_at = NOW()
            WHERE id = $2
        """, password_hash, user_id)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'PASSWORD_CHANGE', 'user', $1, '{}')
        """, user_id)
        
        logger.info(f"Password changed for user {user_id}")
        
        return MessageResponse(
            success=True,
            message="Password changed successfully."
        )


@router.post("/set-initial-password", response_model=MessageResponse)
async def set_initial_password(request: SetInitialPasswordRequest):
    """
    Set initial password after account creation with temp password.
    Used when user clicks the link in their welcome email.
    """
    token_hash = hash_token(request.temp_token)
    
    async with db_pool.acquire() as conn:
        # Find valid temp token
        reset = await conn.fetchrow("""
            SELECT pr.id, pr.user_id, pr.expires_at, pr.used_at
            FROM password_resets pr
            WHERE pr.token_hash = $1 AND pr.is_temp_password = true
        """, token_hash)
        
        if not reset:
            raise HTTPException(status_code=400, detail="Invalid token")
        
        if reset['used_at']:
            raise HTTPException(status_code=400, detail="Token has already been used")
        
        if reset['expires_at'] < datetime.utcnow():
            raise HTTPException(status_code=400, detail="Token has expired")
        
        # Validate new password
        if len(request.new_password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
        
        password_hash = hash_password(request.new_password)
        
        async with conn.transaction():
            # Update password and activate user
            await conn.execute("""
                UPDATE users
                SET 
                    password_hash = $1, 
                    status = 'active',
                    must_change_password = false,
                    updated_at = NOW()
                WHERE id = $2
            """, password_hash, reset['user_id'])
            
            # Mark token as used
            await conn.execute("""
                UPDATE password_resets
                SET used_at = NOW()
                WHERE id = $1
            """, reset['id'])
            
            # Audit log
            await conn.execute("""
                INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
                VALUES ($1, 'INITIAL_PASSWORD_SET', 'user', $1, '{}')
            """, reset['user_id'])
        
        logger.info(f"Initial password set for user {reset['user_id']}")
        
        return MessageResponse(
            success=True,
            message="Password set successfully. You can now log in."
        )


# Admin endpoint to create user with temp password
async def create_user_with_temp_password(
    conn,
    email: str,
    first_name: str = None,
    last_name: str = None,
    role: str = "user"
) -> tuple:
    """
    Create a new user with a temporary password.
    Returns (user_id, temp_password, temp_token).
    Used after successful purchase.
    """
    email = email.lower()
    
    # Check if user exists
    existing = await conn.fetchval(
        "SELECT id FROM users WHERE email = $1",
        email
    )
    if existing:
        raise ValueError("User with this email already exists")
    
    # Generate temp password
    temp_password = generate_temp_password()
    password_hash = hash_password(temp_password)
    
    # Create user
    user = await conn.fetchrow("""
        INSERT INTO users (email, password_hash, role, status, must_change_password)
        VALUES ($1, $2, $3, 'pending', true)
        RETURNING id
    """, email, password_hash, role)
    
    user_id = user['id']
    
    # Create profile if name provided
    if first_name or last_name:
        full_name = f"{first_name or ''} {last_name or ''}".strip()
        await conn.execute("""
            INSERT INTO user_profile (user_id, full_name)
            VALUES ($1, $2)
        """, user_id, full_name)
    
    # Create temp password token for the set-password link
    token = generate_reset_token()
    token_hash = hash_token(token)
    expires_at = datetime.utcnow() + timedelta(days=7)  # 7 days to set password
    
    await conn.execute("""
        INSERT INTO password_resets (user_id, token_hash, expires_at, is_temp_password)
        VALUES ($1, $2, $3, true)
    """, user_id, token_hash, expires_at)
    
    logger.info(f"Created user {user_id} with temp password")
    
    return user_id, temp_password, token


# Email sending (placeholder - implement with SendGrid/etc)
async def send_password_reset_email(email: str, token: str):
    """Send password reset email"""
    reset_url = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/reset-password?token={token}"
    
    # TODO: Implement with email service (SendGrid, etc.)
    logger.info(f"[EMAIL] Password reset link for {email}: {reset_url}")
    
    # Example with SendGrid:
    # from sendgrid import SendGridAPIClient
    # from sendgrid.helpers.mail import Mail
    # 
    # message = Mail(
    #     from_email='noreply@robottraderhub.com',
    #     to_emails=email,
    #     subject='Reset Your Password - RobotTraderHub',
    #     html_content=f'''
    #         <h2>Reset Your Password</h2>
    #         <p>Click the link below to reset your password:</p>
    #         <a href="{reset_url}">Reset Password</a>
    #         <p>This link expires in {RESET_TOKEN_EXPIRE_HOURS} hours.</p>
    #     '''
    # )
    # sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
    # sg.send(message)


async def send_welcome_email_with_temp_password(
    email: str,
    temp_password: str,
    set_password_token: str,
    first_name: str = None
):
    """Send welcome email with temporary password"""
    frontend_url = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    set_password_url = f"{frontend_url}/set-password?token={set_password_token}"
    
    # TODO: Implement with email service
    logger.info(f"[EMAIL] Welcome email for {email}")
    logger.info(f"  Temp password: {temp_password}")
    logger.info(f"  Set password URL: {set_password_url}")

