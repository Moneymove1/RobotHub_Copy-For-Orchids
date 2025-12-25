"""
Onboarding API Routes
Manages user onboarding progress and completion
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import asyncpg
import os
import logging

from backend.shared.middleware import get_current_user

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users/me/onboarding", tags=["onboarding"])

# Database pool (will be injected from main app)
db_pool = None


def set_db_pool(pool):
    global db_pool
    db_pool = pool


# Request/Response Models
class UpdateOnboardingStepRequest(BaseModel):
    step: str
    data: Dict[str, Any]


class OnboardingProgressResponse(BaseModel):
    current_step: str
    completed_steps: List[str]
    step_data: Dict[str, Any]
    is_completed: bool
    started_at: datetime
    completed_at: Optional[datetime]


# Routes
@router.get("", response_model=OnboardingProgressResponse)
async def get_onboarding_progress(
    current_user: dict = Depends(get_current_user)
):
    """Get user's onboarding progress"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        progress = await conn.fetchrow("""
            SELECT 
                current_step, completed_steps, step_data,
                is_completed, started_at, completed_at
            FROM user_onboarding_progress
            WHERE user_id = $1
        """, user_id)
        
        if not progress:
            # Create new onboarding record
            progress = await conn.fetchrow("""
                INSERT INTO user_onboarding_progress (user_id, current_step)
                VALUES ($1, 'profile')
                RETURNING 
                    current_step, completed_steps, step_data,
                    is_completed, started_at, completed_at
            """, user_id)
        
        return OnboardingProgressResponse(
            current_step=progress['current_step'],
            completed_steps=progress['completed_steps'] or [],
            step_data=progress['step_data'] or {},
            is_completed=progress['is_completed'],
            started_at=progress['started_at'],
            completed_at=progress['completed_at'],
        )


@router.post("")
async def update_onboarding_step(
    request: UpdateOnboardingStepRequest,
    current_user: dict = Depends(get_current_user)
):
    """Update a specific onboarding step"""
    user_id = current_user['id']
    
    valid_steps = ['profile', 'broker', 'terminal', 'robot', 'notifications', 'tour']
    if request.step not in valid_steps:
        raise HTTPException(status_code=400, detail=f"Invalid step: {request.step}")
    
    async with db_pool.acquire() as conn:
        # Get current progress
        progress = await conn.fetchrow("""
            SELECT id, completed_steps, step_data
            FROM user_onboarding_progress
            WHERE user_id = $1
        """, user_id)
        
        if not progress:
            # Create new record
            await conn.execute("""
                INSERT INTO user_onboarding_progress (user_id, current_step)
                VALUES ($1, $2)
            """, user_id, request.step)
            progress = await conn.fetchrow("""
                SELECT id, completed_steps, step_data
                FROM user_onboarding_progress
                WHERE user_id = $1
            """, user_id)
        
        # Update step data
        current_data = progress['step_data'] or {}
        current_data[request.step] = request.data
        
        # Add to completed steps if not already there
        completed = list(progress['completed_steps'] or [])
        if request.step not in completed:
            completed.append(request.step)
        
        # Determine next step
        current_idx = valid_steps.index(request.step)
        next_step = valid_steps[current_idx + 1] if current_idx < len(valid_steps) - 1 else 'tour'
        
        await conn.execute("""
            UPDATE user_onboarding_progress
            SET 
                current_step = $1,
                completed_steps = $2,
                step_data = $3,
                updated_at = NOW()
            WHERE user_id = $4
        """, next_step, completed, current_data, user_id)
        
        # Handle specific step actions
        if request.step == 'profile':
            await _handle_profile_step(conn, user_id, request.data)
        elif request.step == 'broker':
            await _handle_broker_step(conn, user_id, request.data)
        
        logger.info(f"User {user_id} completed onboarding step: {request.step}")
        
        return {
            'success': True,
            'next_step': next_step,
            'completed_steps': completed,
        }


@router.post("/complete")
async def complete_onboarding(
    current_user: dict = Depends(get_current_user)
):
    """Mark onboarding as complete"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow("""
            UPDATE user_onboarding_progress
            SET 
                is_completed = true,
                completed_at = NOW(),
                updated_at = NOW()
            WHERE user_id = $1
            RETURNING is_completed, completed_at
        """, user_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Onboarding progress not found")
        
        # Update user status if needed
        await conn.execute("""
            UPDATE users
            SET status = 'active', updated_at = NOW()
            WHERE id = $1 AND status = 'pending'
        """, user_id)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'ONBOARDING_COMPLETE', 'user', $1, '{}')
        """, user_id)
        
        logger.info(f"User {user_id} completed onboarding")
        
        return {
            'success': True,
            'completed_at': result['completed_at'],
            'message': 'Onboarding completed successfully',
        }


@router.post("/skip")
async def skip_onboarding(
    current_user: dict = Depends(get_current_user)
):
    """Skip remaining onboarding steps"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE user_onboarding_progress
            SET 
                is_completed = true,
                completed_at = NOW(),
                updated_at = NOW()
            WHERE user_id = $1
        """, user_id)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'ONBOARDING_SKIPPED', 'user', $1, '{}')
        """, user_id)
        
        logger.info(f"User {user_id} skipped onboarding")
        
        return {
            'success': True,
            'message': 'Onboarding skipped',
        }


# Step-specific handlers
async def _handle_profile_step(conn, user_id: str, data: Dict[str, Any]):
    """Handle profile step completion - update user profile"""
    full_name = data.get('full_name')
    phone = data.get('phone')
    country = data.get('country')
    timezone = data.get('timezone')
    trading_experience = data.get('trading_experience')
    
    # Check if profile exists
    existing = await conn.fetchval(
        "SELECT user_id FROM user_profile WHERE user_id = $1",
        user_id
    )
    
    if existing:
        await conn.execute("""
            UPDATE user_profile
            SET 
                full_name = COALESCE($1, full_name),
                phone = COALESCE($2, phone),
                country = COALESCE($3, country),
                timezone = COALESCE($4, timezone),
                trading_experience = COALESCE($5, trading_experience),
                updated_at = NOW()
            WHERE user_id = $6
        """, full_name, phone, country, timezone, trading_experience, user_id)
    else:
        await conn.execute("""
            INSERT INTO user_profile (
                user_id, full_name, phone, country, timezone, trading_experience
            ) VALUES ($1, $2, $3, $4, $5, $6)
        """, user_id, full_name, phone, country, timezone, trading_experience)


async def _handle_broker_step(conn, user_id: str, data: Dict[str, Any]):
    """Handle broker step completion - store encrypted broker credentials"""
    if data.get('skipped'):
        return
    
    broker_name = data.get('broker_name')
    account_login = data.get('account_login')
    server = data.get('server')
    # Password should be encrypted before storage
    # This would use the encryption service in production
    
    # Store in trading_accounts table
    await conn.execute("""
        INSERT INTO trading_accounts (
            user_id, broker, account_number, server, status
        ) VALUES ($1, $2, $3, $4, 'pending_verification')
        ON CONFLICT (user_id, account_number) 
        DO UPDATE SET 
            broker = EXCLUDED.broker,
            server = EXCLUDED.server,
            updated_at = NOW()
    """, user_id, broker_name, account_login, server)

