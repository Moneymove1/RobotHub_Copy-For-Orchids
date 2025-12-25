"""
Referral Service
Manages referral program and commissions
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import logging
import secrets
import string

logger = logging.getLogger(__name__)


class ReferralService:
    """Service for managing referral program"""
    
    COMMISSION_RATE = 0.10  # 10% commission
    MIN_PAYOUT = 50.0  # Minimum $50 for payout
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def generate_referral_code(self, user_id: str) -> str:
        """Generate unique referral code for user"""
        # Generate a short, memorable code
        chars = string.ascii_uppercase + string.digits
        random_part = ''.join(secrets.choice(chars) for _ in range(6))
        return random_part
    
    async def get_user_referral_code(
        self,
        user_id: str
    ) -> str:
        """Get or create referral code for user"""
        # In production, check if user already has a code
        return self.generate_referral_code(user_id)
    
    async def get_referral_stats(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """Get referral statistics for user"""
        # In production, aggregate from database
        return {
            "total_referrals": 0,
            "active_referrals": 0,
            "total_earnings": 0.0,
            "pending_earnings": 0.0,
            "referral_code": await self.get_user_referral_code(user_id),
        }
    
    async def get_user_referrals(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get list of user's referrals"""
        return []
    
    async def apply_referral_code(
        self,
        new_user_id: str,
        referral_code: str
    ) -> Optional[Dict[str, Any]]:
        """Apply referral code during registration"""
        # Validate code and find referrer
        # Create referral relationship
        logger.info(f"Applied referral code {referral_code} for user {new_user_id}")
        return {
            "referrer_id": None,
            "referral_code": referral_code,
            "applied_at": datetime.utcnow().isoformat(),
        }
    
    async def process_commission(
        self,
        referral_id: str,
        purchase_amount: float,
        product_name: str
    ) -> Dict[str, Any]:
        """Process commission for a referral purchase"""
        commission = purchase_amount * self.COMMISSION_RATE
        
        logger.info(f"Processed commission of ${commission:.2f} for referral {referral_id}")
        
        return {
            "referral_id": referral_id,
            "purchase_amount": purchase_amount,
            "product": product_name,
            "commission_rate": self.COMMISSION_RATE,
            "commission_amount": commission,
            "processed_at": datetime.utcnow().isoformat(),
        }
    
    async def request_payout(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """Request payout of pending earnings"""
        stats = await self.get_referral_stats(user_id)
        
        if stats["pending_earnings"] < self.MIN_PAYOUT:
            raise ValueError(f"Minimum payout amount is ${self.MIN_PAYOUT}")
        
        return {
            "user_id": user_id,
            "amount": stats["pending_earnings"],
            "status": "pending",
            "requested_at": datetime.utcnow().isoformat(),
        }
    
    async def get_payout_history(
        self,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """Get payout history for user"""
        return []
    
    async def admin_approve_payout(
        self,
        payout_id: str,
        admin_id: str
    ) -> Dict[str, Any]:
        """Admin approval of payout request"""
        return {
            "payout_id": payout_id,
            "status": "approved",
            "approved_by": admin_id,
            "approved_at": datetime.utcnow().isoformat(),
        }
    
    async def admin_get_pending_payouts(
        self
    ) -> List[Dict[str, Any]]:
        """Get all pending payout requests for admin"""
        return []

