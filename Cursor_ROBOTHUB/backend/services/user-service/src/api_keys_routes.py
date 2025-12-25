"""
API Keys Routes
User API key management for external integrations
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import secrets
import hashlib
import logging

try:
    import argon2
    from argon2 import PasswordHasher
    ph = PasswordHasher()
    USE_ARGON2 = True
except ImportError:
    USE_ARGON2 = False

from backend.shared.middleware import get_current_user

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/me/api-keys", tags=["api-keys"])

# Database pool (injected from main app)
db_pool = None


def set_db_pool(pool):
    global db_pool
    db_pool = pool


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class CreateApiKeyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    permissions: Optional[Dict[str, bool]] = Field(
        default={"read": True, "trade": False}
    )
    rate_limit: Optional[int] = Field(default=60, ge=1, le=1000)
    expires_in_days: Optional[int] = Field(default=None, ge=1, le=365)


class ApiKeyResponse(BaseModel):
    id: str
    name: str
    key_prefix: str
    permissions: Dict[str, bool]
    rate_limit: int
    last_used_at: Optional[datetime]
    total_requests: int
    expires_at: Optional[datetime]
    created_at: datetime


class ApiKeyCreatedResponse(ApiKeyResponse):
    api_key: str  # Only returned once at creation


class RevokeApiKeyRequest(BaseModel):
    reason: Optional[str] = None


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def generate_api_key() -> tuple:
    """Generate a new API key.
    
    Returns:
        Tuple of (raw_key, prefix, hash)
    """
    # Format: rth_{random_hex}
    random_part = secrets.token_hex(28)  # 56 chars
    raw_key = f"rth_{random_part}"
    prefix = raw_key[:12]
    
    # Hash using argon2 if available, else sha256
    if USE_ARGON2:
        key_hash = ph.hash(raw_key)
    else:
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    
    return raw_key, prefix, key_hash


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    """Verify an API key against stored hash."""
    if USE_ARGON2:
        try:
            ph.verify(stored_hash, raw_key)
            return True
        except argon2.exceptions.VerifyMismatchError:
            return False
    else:
        computed = hashlib.sha256(raw_key.encode()).hexdigest()
        return secrets.compare_digest(computed, stored_hash)


# ============================================================================
# ROUTES
# ============================================================================

@router.get("", response_model=List[ApiKeyResponse])
async def list_api_keys(
    current_user: dict = Depends(get_current_user)
):
    """List all API keys for the current user."""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                id, name, key_prefix, permissions, rate_limit,
                last_used_at, total_requests, expires_at, created_at
            FROM user_api_keys
            WHERE user_id = $1 AND revoked_at IS NULL
            ORDER BY created_at DESC
        """, user_id)
        
        return [
            ApiKeyResponse(
                id=str(row['id']),
                name=row['name'],
                key_prefix=row['key_prefix'],
                permissions=row['permissions'] or {"read": True},
                rate_limit=row['rate_limit'],
                last_used_at=row['last_used_at'],
                total_requests=row['total_requests'] or 0,
                expires_at=row['expires_at'],
                created_at=row['created_at'],
            )
            for row in rows
        ]


@router.post("", response_model=ApiKeyCreatedResponse, status_code=201)
async def create_api_key(
    request: CreateApiKeyRequest,
    current_user: dict = Depends(get_current_user)
):
    """Create a new API key. The key is only shown once."""
    user_id = current_user['id']
    
    # Check key limit (max 10 per user)
    async with db_pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM user_api_keys
            WHERE user_id = $1 AND revoked_at IS NULL
        """, user_id)
        
        if count >= 10:
            raise HTTPException(
                status_code=400,
                detail="Maximum of 10 API keys allowed per user"
            )
        
        # Generate key
        raw_key, prefix, key_hash = generate_api_key()
        
        # Calculate expiry
        expires_at = None
        if request.expires_in_days:
            from datetime import timedelta
            expires_at = datetime.utcnow() + timedelta(days=request.expires_in_days)
        
        # Insert
        row = await conn.fetchrow("""
            INSERT INTO user_api_keys (
                user_id, name, key_prefix, key_hash, 
                permissions, rate_limit, expires_at
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id, created_at
        """, 
            user_id, request.name, prefix, key_hash,
            request.permissions, request.rate_limit, expires_at
        )
        
        logger.info(f"API key created for user {user_id}: {prefix}...")
        
        return ApiKeyCreatedResponse(
            id=str(row['id']),
            name=request.name,
            key_prefix=prefix,
            permissions=request.permissions,
            rate_limit=request.rate_limit,
            last_used_at=None,
            total_requests=0,
            expires_at=expires_at,
            created_at=row['created_at'],
            api_key=raw_key,  # Only returned once!
        )


@router.delete("/{key_id}")
async def revoke_api_key(
    key_id: str,
    body: Optional[RevokeApiKeyRequest] = None,
    current_user: dict = Depends(get_current_user)
):
    """Revoke an API key."""
    user_id = current_user['id']
    reason = body.reason if body else None
    
    async with db_pool.acquire() as conn:
        # Verify ownership
        existing = await conn.fetchrow("""
            SELECT id, name FROM user_api_keys
            WHERE id = $1 AND user_id = $2 AND revoked_at IS NULL
        """, key_id, user_id)
        
        if not existing:
            raise HTTPException(status_code=404, detail="API key not found")
        
        # Revoke
        await conn.execute("""
            UPDATE user_api_keys
            SET revoked_at = NOW(), revoked_reason = $1
            WHERE id = $2
        """, reason, key_id)
        
        logger.info(f"API key revoked for user {user_id}: {key_id}")
        
        return {"ok": True, "message": f"API key '{existing['name']}' revoked"}


@router.get("/{key_id}", response_model=ApiKeyResponse)
async def get_api_key(
    key_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get details of a specific API key."""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                id, name, key_prefix, permissions, rate_limit,
                last_used_at, total_requests, expires_at, created_at
            FROM user_api_keys
            WHERE id = $1 AND user_id = $2 AND revoked_at IS NULL
        """, key_id, user_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="API key not found")
        
        return ApiKeyResponse(
            id=str(row['id']),
            name=row['name'],
            key_prefix=row['key_prefix'],
            permissions=row['permissions'] or {"read": True},
            rate_limit=row['rate_limit'],
            last_used_at=row['last_used_at'],
            total_requests=row['total_requests'] or 0,
            expires_at=row['expires_at'],
            created_at=row['created_at'],
        )


# ============================================================================
# API KEY AUTHENTICATION (for use by other services)
# ============================================================================

async def authenticate_api_key(raw_key: str) -> Optional[Dict[str, Any]]:
    """Authenticate a request using an API key.
    
    Args:
        raw_key: The raw API key from the request
        
    Returns:
        Dict with user_id and permissions if valid, None otherwise
    """
    if not raw_key or not raw_key.startswith("rth_"):
        return None
    
    prefix = raw_key[:12]
    
    async with db_pool.acquire() as conn:
        # Find candidates with matching prefix
        rows = await conn.fetch("""
            SELECT id, user_id, key_hash, permissions, rate_limit, expires_at
            FROM user_api_keys
            WHERE key_prefix = $1 AND revoked_at IS NULL
        """, prefix)
        
        for row in rows:
            # Check expiry
            if row['expires_at'] and row['expires_at'] < datetime.utcnow():
                continue
            
            # Verify hash
            if verify_api_key(raw_key, row['key_hash']):
                # Update last used
                await conn.execute("""
                    UPDATE user_api_keys
                    SET last_used_at = NOW(), total_requests = total_requests + 1
                    WHERE id = $1
                """, row['id'])
                
                return {
                    "api_key_id": str(row['id']),
                    "user_id": str(row['user_id']),
                    "permissions": row['permissions'],
                    "rate_limit": row['rate_limit'],
                }
        
        return None

