"""
Referral & Affiliate Routes - Complete referral system API
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid
import secrets
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from middleware import require_role, get_current_user
from logger import get_logger

router = APIRouter(prefix="/api", tags=["Referrals"])
logger = get_logger("referral-routes")


class ReferralStatus(str, Enum):
    PENDING = "pending"
    CONVERTED = "converted"
    EXPIRED = "expired"


class PayoutStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AffiliateTier(str, Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"


# ============ Models ============

class ReferralCode(BaseModel):
    id: str
    user_id: str
    code: str
    uses: int = 0
    total_earnings: float = 0
    is_active: bool = True
    created_at: datetime


class Referral(BaseModel):
    id: str
    referrer_id: str
    referred_id: str
    referral_code: str
    status: ReferralStatus
    converted_at: Optional[datetime] = None
    first_purchase_amount: Optional[float] = None
    commission_earned: float = 0
    created_at: datetime


class ReferralEarning(BaseModel):
    id: str
    referrer_id: str
    referral_id: str
    order_id: str
    commission_rate: float
    commission_amount: float
    status: str
    created_at: datetime


class AffiliatePayout(BaseModel):
    id: str
    user_id: str
    amount: float
    payment_method: str
    payment_details: Optional[dict] = None
    status: PayoutStatus
    processed_at: Optional[datetime] = None
    created_at: datetime


class AffiliateStats(BaseModel):
    total_referrals: int = 0
    converted_referrals: int = 0
    conversion_rate: float = 0
    total_earnings: float = 0
    pending_earnings: float = 0
    paid_earnings: float = 0
    current_tier: AffiliateTier = AffiliateTier.BRONZE
    next_tier_threshold: float = 0


class CreatePayoutRequest(BaseModel):
    amount: float = Field(..., gt=0)
    payment_method: str = Field(..., regex="^(paypal|bank_transfer|crypto)$")
    payment_details: dict


# ============ Tier Configuration ============

TIER_CONFIG = {
    AffiliateTier.BRONZE: {
        "min_referrals": 0,
        "commission_rate": 0.10,  # 10%
        "min_payout": 50
    },
    AffiliateTier.SILVER: {
        "min_referrals": 10,
        "commission_rate": 0.15,  # 15%
        "min_payout": 25
    },
    AffiliateTier.GOLD: {
        "min_referrals": 50,
        "commission_rate": 0.20,  # 20%
        "min_payout": 10
    },
    AffiliateTier.PLATINUM: {
        "min_referrals": 100,
        "commission_rate": 0.25,  # 25%
        "min_payout": 0
    }
}


def get_user_tier(converted_referrals: int) -> AffiliateTier:
    """Determine user's affiliate tier based on converted referrals"""
    if converted_referrals >= 100:
        return AffiliateTier.PLATINUM
    elif converted_referrals >= 50:
        return AffiliateTier.GOLD
    elif converted_referrals >= 10:
        return AffiliateTier.SILVER
    return AffiliateTier.BRONZE


def get_commission_rate(tier: AffiliateTier) -> float:
    """Get commission rate for tier"""
    return TIER_CONFIG[tier]["commission_rate"]


# ============ User Endpoints ============

@router.get("/me/referral-code", response_model=ReferralCode)
async def get_my_referral_code(
    current_user: dict = Depends(get_current_user)
):
    """Get or create user's referral code"""
    conn = await get_db_connection()
    try:
        # Check if code exists
        code = await conn.fetchrow(
            "SELECT * FROM referral_codes WHERE user_id = $1",
            current_user["id"]
        )
        
        if not code:
            # Generate new code
            code_id = str(uuid.uuid4())
            referral_code = secrets.token_urlsafe(8).upper()[:8]
            now = datetime.utcnow()
            
            await conn.execute("""
                INSERT INTO referral_codes (id, user_id, code, uses, total_earnings, is_active, created_at)
                VALUES ($1, $2, $3, 0, 0, true, $4)
            """, code_id, current_user["id"], referral_code, now)
            
            return ReferralCode(
                id=code_id,
                user_id=current_user["id"],
                code=referral_code,
                uses=0,
                total_earnings=0,
                is_active=True,
                created_at=now
            )
        
        return ReferralCode(**dict(code))
    finally:
        await conn.close()


@router.get("/me/referrals", response_model=List[Referral])
async def get_my_referrals(
    status: Optional[ReferralStatus] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """Get list of users referred by current user"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM referrals WHERE referrer_id = $1"
        params = [current_user["id"]]
        param_count = 2
        
        if status:
            query += f" AND status = ${param_count}"
            params.append(status.value)
            param_count += 1
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count} OFFSET ${param_count + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [Referral(**dict(row)) for row in rows]
    finally:
        await conn.close()


@router.get("/me/referral-stats", response_model=AffiliateStats)
async def get_my_referral_stats(
    current_user: dict = Depends(get_current_user)
):
    """Get referral statistics for current user"""
    conn = await get_db_connection()
    try:
        # Get referral counts
        stats = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'converted') as converted
            FROM referrals WHERE referrer_id = $1
        """, current_user["id"])
        
        total = stats["total"] or 0
        converted = stats["converted"] or 0
        
        # Get earnings
        earnings = await conn.fetchrow("""
            SELECT 
                COALESCE(SUM(commission_amount), 0) as total_earnings,
                COALESCE(SUM(commission_amount) FILTER (WHERE status = 'pending'), 0) as pending,
                COALESCE(SUM(commission_amount) FILTER (WHERE status = 'paid'), 0) as paid
            FROM referral_earnings WHERE referrer_id = $1
        """, current_user["id"])
        
        tier = get_user_tier(converted)
        
        # Calculate next tier threshold
        next_threshold = 0
        if tier == AffiliateTier.BRONZE:
            next_threshold = 10
        elif tier == AffiliateTier.SILVER:
            next_threshold = 50
        elif tier == AffiliateTier.GOLD:
            next_threshold = 100
        
        return AffiliateStats(
            total_referrals=total,
            converted_referrals=converted,
            conversion_rate=(converted / total * 100) if total > 0 else 0,
            total_earnings=float(earnings["total_earnings"]),
            pending_earnings=float(earnings["pending"]),
            paid_earnings=float(earnings["paid"]),
            current_tier=tier,
            next_tier_threshold=next_threshold
        )
    finally:
        await conn.close()


@router.get("/me/referral-earnings", response_model=List[ReferralEarning])
async def get_my_earnings(
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(get_current_user)
):
    """Get earnings history"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT * FROM referral_earnings 
            WHERE referrer_id = $1 
            ORDER BY created_at DESC 
            LIMIT $2 OFFSET $3
        """, current_user["id"], limit, offset)
        
        return [ReferralEarning(**dict(row)) for row in rows]
    finally:
        await conn.close()


@router.post("/me/request-payout", response_model=AffiliatePayout)
async def request_payout(
    request: CreatePayoutRequest,
    current_user: dict = Depends(get_current_user)
):
    """Request a payout of affiliate earnings"""
    conn = await get_db_connection()
    try:
        # Get available balance
        balance = await conn.fetchval("""
            SELECT COALESCE(SUM(commission_amount), 0)
            FROM referral_earnings 
            WHERE referrer_id = $1 AND status = 'pending'
        """, current_user["id"])
        
        if balance < request.amount:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient balance. Available: ${balance:.2f}"
            )
        
        # Check tier minimum payout
        stats = await get_my_referral_stats(current_user)
        min_payout = TIER_CONFIG[stats.current_tier]["min_payout"]
        
        if request.amount < min_payout:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum payout for {stats.current_tier.value} tier is ${min_payout}"
            )
        
        # Create payout request
        payout_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO affiliate_payouts 
            (id, user_id, amount, payment_method, payment_details, status, created_at)
            VALUES ($1, $2, $3, $4, $5, 'pending', $6)
        """, payout_id, current_user["id"], request.amount, 
            request.payment_method, str(request.payment_details), now)
        
        logger.info(f"Payout request created: {payout_id} for ${request.amount}")
        
        return AffiliatePayout(
            id=payout_id,
            user_id=current_user["id"],
            amount=request.amount,
            payment_method=request.payment_method,
            payment_details=request.payment_details,
            status=PayoutStatus.PENDING,
            created_at=now
        )
    finally:
        await conn.close()


# ============ Referral Registration ============

@router.post("/referrals/register")
async def register_referral(
    referral_code: str,
    current_user: dict = Depends(get_current_user)
):
    """Register that current user was referred by someone"""
    conn = await get_db_connection()
    try:
        # Find referral code
        code = await conn.fetchrow(
            "SELECT * FROM referral_codes WHERE code = $1 AND is_active = true",
            referral_code.upper()
        )
        
        if not code:
            raise HTTPException(status_code=404, detail="Invalid referral code")
        
        if code["user_id"] == current_user["id"]:
            raise HTTPException(status_code=400, detail="Cannot use your own referral code")
        
        # Check if already referred
        existing = await conn.fetchrow(
            "SELECT * FROM referrals WHERE referred_id = $1",
            current_user["id"]
        )
        
        if existing:
            raise HTTPException(status_code=400, detail="You have already been referred")
        
        # Create referral
        referral_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO referrals (id, referrer_id, referred_id, referral_code, status, created_at)
            VALUES ($1, $2, $3, $4, 'pending', $5)
        """, referral_id, code["user_id"], current_user["id"], referral_code.upper(), now)
        
        # Increment code uses
        await conn.execute(
            "UPDATE referral_codes SET uses = uses + 1 WHERE id = $1",
            code["id"]
        )
        
        logger.info(f"Referral registered: {current_user['id']} by {code['user_id']}")
        
        return {"message": "Referral registered successfully"}
    finally:
        await conn.close()


# ============ Internal: Process Referral Commission ============

async def process_referral_commission(
    user_id: str,
    order_id: str,
    order_amount: float
):
    """Process commission for a referral when user makes a purchase"""
    conn = await get_db_connection()
    try:
        # Find pending referral
        referral = await conn.fetchrow(
            "SELECT * FROM referrals WHERE referred_id = $1 AND status = 'pending'",
            user_id
        )
        
        if not referral:
            return
        
        # Get referrer's tier and commission rate
        stats = await conn.fetchrow("""
            SELECT COUNT(*) FILTER (WHERE status = 'converted') as converted
            FROM referrals WHERE referrer_id = $1
        """, referral["referrer_id"])
        
        tier = get_user_tier(stats["converted"] or 0)
        commission_rate = get_commission_rate(tier)
        commission_amount = order_amount * commission_rate
        
        now = datetime.utcnow()
        
        # Update referral status
        await conn.execute("""
            UPDATE referrals SET 
                status = 'converted',
                converted_at = $1,
                first_purchase_amount = $2,
                commission_earned = $3
            WHERE id = $4
        """, now, order_amount, commission_amount, referral["id"])
        
        # Create earnings record
        earning_id = str(uuid.uuid4())
        await conn.execute("""
            INSERT INTO referral_earnings 
            (id, referrer_id, referral_id, order_id, commission_rate, commission_amount, status, created_at)
            VALUES ($1, $2, $3, $4, $5, $6, 'pending', $7)
        """, earning_id, referral["referrer_id"], referral["id"], 
            order_id, commission_rate, commission_amount, now)
        
        # Update referral code total earnings
        await conn.execute("""
            UPDATE referral_codes SET total_earnings = total_earnings + $1
            WHERE user_id = $2
        """, commission_amount, referral["referrer_id"])
        
        logger.info(
            f"Referral commission processed: {referral['referrer_id']} earned ${commission_amount:.2f}"
        )
    finally:
        await conn.close()


# ============ Admin Endpoints ============

@router.get("/admin/affiliates", response_model=List[dict])
async def admin_list_affiliates(
    tier: Optional[AffiliateTier] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: List all affiliates"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT 
                rc.*,
                u.email,
                u.first_name,
                u.last_name,
                (SELECT COUNT(*) FROM referrals WHERE referrer_id = rc.user_id) as total_referrals,
                (SELECT COUNT(*) FROM referrals WHERE referrer_id = rc.user_id AND status = 'converted') as converted_referrals
            FROM referral_codes rc
            JOIN users u ON rc.user_id = u.id
            ORDER BY rc.total_earnings DESC
            LIMIT $1 OFFSET $2
        """, limit, offset)
        
        return [dict(row) for row in rows]
    finally:
        await conn.close()


@router.get("/admin/payouts", response_model=List[AffiliatePayout])
async def admin_list_payouts(
    status: Optional[PayoutStatus] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: List all payout requests"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM affiliate_payouts WHERE 1=1"
        params = []
        param_count = 1
        
        if status:
            query += f" AND status = ${param_count}"
            params.append(status.value)
            param_count += 1
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count} OFFSET ${param_count + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [AffiliatePayout(**dict(row)) for row in rows]
    finally:
        await conn.close()


@router.post("/admin/payouts/{payout_id}/process")
async def admin_process_payout(
    payout_id: str,
    action: str = Query(..., regex="^(approve|reject)$"),
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Process a payout request"""
    conn = await get_db_connection()
    try:
        payout = await conn.fetchrow(
            "SELECT * FROM affiliate_payouts WHERE id = $1",
            payout_id
        )
        
        if not payout:
            raise HTTPException(status_code=404, detail="Payout not found")
        
        if payout["status"] != PayoutStatus.PENDING.value:
            raise HTTPException(status_code=400, detail="Payout already processed")
        
        now = datetime.utcnow()
        
        if action == "approve":
            # Mark earnings as paid
            await conn.execute("""
                UPDATE referral_earnings SET status = 'paid'
                WHERE referrer_id = $1 AND status = 'pending'
            """, payout["user_id"])
            
            await conn.execute("""
                UPDATE affiliate_payouts 
                SET status = 'completed', processed_at = $1 
                WHERE id = $2
            """, now, payout_id)
            
            logger.info(f"Payout {payout_id} approved by admin {current_user['id']}")
            return {"message": "Payout approved", "status": "completed"}
        else:
            await conn.execute("""
                UPDATE affiliate_payouts SET status = 'failed', processed_at = $1 WHERE id = $2
            """, now, payout_id)
            
            logger.info(f"Payout {payout_id} rejected by admin {current_user['id']}")
            return {"message": "Payout rejected", "status": "failed"}
    finally:
        await conn.close()


@router.get("/admin/referrals/stats")
async def admin_referral_stats(
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Get overall referral program statistics"""
    conn = await get_db_connection()
    try:
        stats = await conn.fetchrow("""
            SELECT 
                (SELECT COUNT(*) FROM referral_codes) as total_affiliates,
                (SELECT COUNT(*) FROM referrals) as total_referrals,
                (SELECT COUNT(*) FROM referrals WHERE status = 'converted') as converted_referrals,
                (SELECT COALESCE(SUM(commission_amount), 0) FROM referral_earnings) as total_commissions,
                (SELECT COALESCE(SUM(commission_amount), 0) FROM referral_earnings WHERE status = 'pending') as pending_commissions,
                (SELECT COALESCE(SUM(amount), 0) FROM affiliate_payouts WHERE status = 'completed') as total_paid
        """)
        
        return dict(stats)
    finally:
        await conn.close()

