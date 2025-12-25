"""
Onboarding Service
Manages user onboarding progress through wizard steps
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# ONBOARDING STEPS DEFINITION
# ============================================================================

ONBOARDING_STEPS = [
    {
        "key": "verify_email",
        "title": "Verify Your Email",
        "description": "Confirm your email address to secure your account",
        "is_skippable": False,
        "required_for": [],  # No dependencies
    },
    {
        "key": "profile",
        "title": "Complete Your Profile",
        "description": "Tell us about yourself and your trading experience",
        "is_skippable": True,
        "required_for": [],
    },
    {
        "key": "connect_mt5",
        "title": "Connect MT5 Account",
        "description": "Link your MetaTrader 5 account for trading",
        "is_skippable": True,
        "required_for": ["terminal", "robot"],  # Required before using terminal or robots
    },
    {
        "key": "create_robot",
        "title": "Create Your First Robot",
        "description": "Set up and configure your first trading robot",
        "is_skippable": True,
        "required_for": [],
    },
    {
        "key": "tour",
        "title": "Platform Tour",
        "description": "Take a quick tour of the platform features",
        "is_skippable": True,
        "required_for": [],
    },
]

STEP_KEYS = [s["key"] for s in ONBOARDING_STEPS]


# ============================================================================
# SERVICE CLASS
# ============================================================================

class OnboardingService:
    """Service for managing user onboarding."""
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
    
    async def get_progress(self, user_id: str) -> Dict[str, Any]:
        """Get user's onboarding progress.
        
        Returns:
            Dict with steps, current_step, is_complete, percentage
        """
        async with self.db_pool.acquire() as conn:
            # Get all step records
            rows = await conn.fetch("""
                SELECT step_key, status, meta_json, completed_at
                FROM user_onboarding_progress
                WHERE user_id = $1
            """, user_id)
            
            # Build step status map
            step_status = {row["step_key"]: row for row in rows}
            
            # Build response
            steps = []
            completed_count = 0
            current_step = None
            
            for step_def in ONBOARDING_STEPS:
                key = step_def["key"]
                record = step_status.get(key)
                
                if record:
                    status = record["status"]
                    meta = record["meta_json"] or {}
                    completed_at = record["completed_at"]
                else:
                    status = "pending"
                    meta = {}
                    completed_at = None
                
                is_done = status in ("done", "skipped")
                if is_done:
                    completed_count += 1
                
                if not is_done and current_step is None:
                    current_step = key
                
                steps.append({
                    "key": key,
                    "title": step_def["title"],
                    "description": step_def["description"],
                    "status": status,
                    "is_skippable": step_def["is_skippable"],
                    "meta": meta,
                    "completed_at": completed_at.isoformat() if completed_at else None,
                })
            
            is_complete = completed_count >= len(ONBOARDING_STEPS)
            percentage = int((completed_count / len(ONBOARDING_STEPS)) * 100)
            
            return {
                "steps": steps,
                "current_step": current_step if not is_complete else None,
                "is_complete": is_complete,
                "percentage": percentage,
                "total_steps": len(ONBOARDING_STEPS),
                "completed_steps": completed_count,
            }
    
    async def start_step(
        self, 
        user_id: str, 
        step_key: str
    ) -> Dict[str, Any]:
        """Mark a step as in_progress.
        
        Returns:
            Updated step record
        """
        if step_key not in STEP_KEYS:
            raise ValueError(f"Unknown step: {step_key}")
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                INSERT INTO user_onboarding_progress (user_id, step_key, status, started_at)
                VALUES ($1, $2, 'in_progress', NOW())
                ON CONFLICT (user_id, step_key) DO UPDATE
                SET status = 'in_progress', 
                    started_at = COALESCE(user_onboarding_progress.started_at, NOW()),
                    updated_at = NOW()
                RETURNING id, step_key, status, started_at, completed_at
            """, user_id, step_key)
            
            return {
                "step_key": row["step_key"],
                "status": row["status"],
                "started_at": row["started_at"].isoformat() if row["started_at"] else None,
            }
    
    async def complete_step(
        self, 
        user_id: str, 
        step_key: str,
        meta: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Mark a step as done.
        
        Args:
            user_id: User ID
            step_key: Step key
            meta: Optional metadata to store (e.g., broker connected, robot id)
        
        Returns:
            Updated progress
        """
        if step_key not in STEP_KEYS:
            raise ValueError(f"Unknown step: {step_key}")
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO user_onboarding_progress (
                    user_id, step_key, status, meta_json, completed_at
                )
                VALUES ($1, $2, 'done', $3, NOW())
                ON CONFLICT (user_id, step_key) DO UPDATE
                SET status = 'done',
                    meta_json = COALESCE($3, user_onboarding_progress.meta_json),
                    completed_at = NOW(),
                    updated_at = NOW()
            """, user_id, step_key, meta)
            
            logger.info(f"User {user_id} completed onboarding step: {step_key}")
            
            return await self.get_progress(user_id)
    
    async def skip_step(
        self, 
        user_id: str, 
        step_key: str
    ) -> Dict[str, Any]:
        """Skip an optional step.
        
        Returns:
            Updated progress
        """
        if step_key not in STEP_KEYS:
            raise ValueError(f"Unknown step: {step_key}")
        
        # Check if skippable
        step_def = next((s for s in ONBOARDING_STEPS if s["key"] == step_key), None)
        if not step_def or not step_def["is_skippable"]:
            raise ValueError(f"Step cannot be skipped: {step_key}")
        
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO user_onboarding_progress (user_id, step_key, status, completed_at)
                VALUES ($1, $2, 'skipped', NOW())
                ON CONFLICT (user_id, step_key) DO UPDATE
                SET status = 'skipped',
                    completed_at = NOW(),
                    updated_at = NOW()
            """, user_id, step_key)
            
            logger.info(f"User {user_id} skipped onboarding step: {step_key}")
            
            return await self.get_progress(user_id)
    
    async def reset_progress(self, user_id: str) -> Dict[str, Any]:
        """Reset all onboarding progress for a user.
        
        Returns:
            Fresh progress state
        """
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                DELETE FROM user_onboarding_progress
                WHERE user_id = $1
            """, user_id)
            
            logger.info(f"User {user_id} onboarding progress reset")
            
            return await self.get_progress(user_id)
    
    async def check_gate(
        self, 
        user_id: str, 
        feature: str
    ) -> Dict[str, Any]:
        """Check if user has completed required onboarding steps for a feature.
        
        Args:
            user_id: User ID
            feature: Feature key (e.g., 'terminal', 'robot')
        
        Returns:
            Dict with allowed, missing_steps
        """
        async with self.db_pool.acquire() as conn:
            # Find steps required for this feature
            required_steps = []
            for step in ONBOARDING_STEPS:
                if feature in step.get("required_for", []):
                    required_steps.append(step["key"])
            
            if not required_steps:
                return {"allowed": True, "missing_steps": []}
            
            # Check which required steps are complete
            completed = await conn.fetch("""
                SELECT step_key FROM user_onboarding_progress
                WHERE user_id = $1 
                  AND step_key = ANY($2)
                  AND status IN ('done', 'skipped')
            """, user_id, required_steps)
            
            completed_keys = {row["step_key"] for row in completed}
            missing = [s for s in required_steps if s not in completed_keys]
            
            return {
                "allowed": len(missing) == 0,
                "missing_steps": missing,
            }
    
    async def auto_complete_email_verified(self, user_id: str) -> None:
        """Auto-complete verify_email step when user verifies email.
        
        Called by auth service when email is verified.
        """
        await self.complete_step(user_id, "verify_email", {"auto_completed": True})
    
    async def auto_complete_on_purchase(
        self, 
        user_id: str, 
        product_type: str
    ) -> None:
        """Auto-complete certain steps based on purchase.
        
        E.g., buying a robot might skip the 'create_robot' step.
        """
        if product_type == "robot":
            progress = await self.get_progress(user_id)
            for step in progress["steps"]:
                if step["key"] == "create_robot" and step["status"] == "pending":
                    await self.complete_step(
                        user_id, 
                        "create_robot", 
                        {"auto_completed_by_purchase": True}
                    )

