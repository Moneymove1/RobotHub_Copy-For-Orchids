"""
Payout Routes
Affiliate/referral payout management
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
import logging

from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# ROUTERS
# ============================================================================

router = APIRouter(prefix="/api", tags=["payouts"])
admin_router = APIRouter(prefix="/api/admin/payouts", tags=["admin-payouts"])

# Database pool
db_pool = None


def set_db_pool(pool):
    global db_pool
    db_pool = pool


# ============================================================================
# MODELS
# ============================================================================

class RequestPayoutRequest(BaseModel):
    amount_cents: int = Field(..., gt=0)
    method: str = Field(default="bank", pattern="^(bank|paypal|crypto|wire)$")
    details: Dict[str, Any] = Field(...)  # Account info based on method


class PayoutResponse(BaseModel):
    id: str
    amount_cents: int
    currency: str
    method: str
    status: str
    created_at: datetime
    processed_at: Optional[datetime]


class PayoutStatsResponse(BaseModel):
    total_earned_cents: int
    total_paid_cents: int
    pending_cents: int
    available_cents: int
    referral_count: int


class AdminProcessPayoutRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    admin_note: Optional[str] = None
    external_ref: Optional[str] = None


class PayoutListResponse(BaseModel):
    items: List[PayoutResponse]
    total: int
    page: int
    page_size: int


# ============================================================================
# MEMBER ROUTES
# ============================================================================

@router.get("/me/payouts/stats", response_model=PayoutStatsResponse)
async def get_payout_stats(
    current_user: dict = Depends(get_current_user)
):
    """Get current user's payout statistics."""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Total earned from referrals
        total_earned = await conn.fetchval("""
            SELECT COALESCE(SUM(commission_cents), 0)
            FROM referral_commissions
            WHERE referrer_id = $1
        """, user_id) or 0
        
        # Total paid out
        total_paid = await conn.fetchval("""
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM payout_requests
            WHERE user_id = $1 AND status = 'paid'
        """, user_id) or 0
        
        # Pending payouts
        pending = await conn.fetchval("""
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM payout_requests
            WHERE user_id = $1 AND status IN ('pending', 'approved', 'processing')
        """, user_id) or 0
        
        # Referral count
        referral_count = await conn.fetchval("""
            SELECT COUNT(*)
            FROM referrals
            WHERE referrer_id = $1
        """, user_id) or 0
        
        available = total_earned - total_paid - pending
        
        return PayoutStatsResponse(
            total_earned_cents=total_earned,
            total_paid_cents=total_paid,
            pending_cents=pending,
            available_cents=max(0, available),
            referral_count=referral_count,
        )


@router.get("/me/payouts", response_model=PayoutListResponse)
async def list_my_payouts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """List current user's payout requests."""
    user_id = current_user['id']
    offset = (page - 1) * page_size
    
    async with db_pool.acquire() as conn:
        where_clauses = ["user_id = $1"]
        params = [user_id]
        
        if status:
            where_clauses.append("status = $2")
            params.append(status)
        
        where_sql = " AND ".join(where_clauses)
        
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM payout_requests WHERE {where_sql}",
            *params
        )
        
        params.extend([page_size, offset])
        rows = await conn.fetch(f"""
            SELECT id, amount_cents, currency, method, status, 
                   created_at, processed_at
            FROM payout_requests
            WHERE {where_sql}
            ORDER BY created_at DESC
            LIMIT ${len(params) - 1} OFFSET ${len(params)}
        """, *params)
        
        items = [
            PayoutResponse(
                id=str(row['id']),
                amount_cents=row['amount_cents'],
                currency=row['currency'],
                method=row['method'],
                status=row['status'],
                created_at=row['created_at'],
                processed_at=row['processed_at'],
            )
            for row in rows
        ]
        
        return PayoutListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )


@router.post("/me/payouts", response_model=PayoutResponse, status_code=201)
async def request_payout(
    request: RequestPayoutRequest,
    current_user: dict = Depends(get_current_user)
):
    """Request a new payout."""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Check available balance
        stats = await get_payout_stats(current_user)
        if request.amount_cents > stats.available_cents:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient balance. Available: {stats.available_cents} cents"
            )
        
        # Minimum payout check
        min_payout = 10000  # $100 minimum
        if request.amount_cents < min_payout:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum payout is ${min_payout / 100}"
            )
        
        # Create payout request
        row = await conn.fetchrow("""
            INSERT INTO payout_requests (
                user_id, amount_cents, currency, method, details_json, status
            )
            VALUES ($1, $2, 'USD', $3, $4, 'pending')
            RETURNING id, amount_cents, currency, method, status, created_at
        """, user_id, request.amount_cents, request.method, request.details)
        
        logger.info(f"Payout requested by user {user_id}: {request.amount_cents} cents")
        
        return PayoutResponse(
            id=str(row['id']),
            amount_cents=row['amount_cents'],
            currency=row['currency'],
            method=row['method'],
            status=row['status'],
            created_at=row['created_at'],
            processed_at=None,
        )


# ============================================================================
# ADMIN ROUTES
# ============================================================================

@admin_router.get("", response_model=PayoutListResponse)
async def admin_list_payouts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    user_id: Optional[str] = None,
    current_user: dict = Depends(require_admin)
):
    """Admin: List all payout requests."""
    offset = (page - 1) * page_size
    
    async with db_pool.acquire() as conn:
        where_clauses = ["1=1"]
        params = []
        param_idx = 1
        
        if status:
            where_clauses.append(f"status = ${param_idx}")
            params.append(status)
            param_idx += 1
        
        if user_id:
            where_clauses.append(f"user_id = ${param_idx}")
            params.append(user_id)
            param_idx += 1
        
        where_sql = " AND ".join(where_clauses)
        
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM payout_requests WHERE {where_sql}",
            *params
        )
        
        params.extend([page_size, offset])
        rows = await conn.fetch(f"""
            SELECT id, user_id, amount_cents, currency, method, status,
                   admin_note, processed_by, external_ref,
                   created_at, processed_at, paid_at
            FROM payout_requests
            WHERE {where_sql}
            ORDER BY 
                CASE status WHEN 'pending' THEN 0 ELSE 1 END,
                created_at DESC
            LIMIT ${param_idx} OFFSET ${param_idx + 1}
        """, *params)
        
        items = [
            PayoutResponse(
                id=str(row['id']),
                amount_cents=row['amount_cents'],
                currency=row['currency'],
                method=row['method'],
                status=row['status'],
                created_at=row['created_at'],
                processed_at=row['processed_at'],
            )
            for row in rows
        ]
        
        return PayoutListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )


@admin_router.post("/{payout_id}/process")
async def admin_process_payout(
    payout_id: str,
    request: AdminProcessPayoutRequest,
    current_user: dict = Depends(require_admin)
):
    """Admin: Approve or reject a payout request."""
    admin_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Check payout exists and is pending
        existing = await conn.fetchrow("""
            SELECT id, user_id, status, amount_cents
            FROM payout_requests
            WHERE id = $1
        """, payout_id)
        
        if not existing:
            raise HTTPException(status_code=404, detail="Payout not found")
        
        if existing['status'] not in ('pending', 'approved'):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot process payout with status: {existing['status']}"
            )
        
        if request.action == 'approve':
            new_status = 'approved'
        else:
            new_status = 'rejected'
        
        await conn.execute("""
            UPDATE payout_requests
            SET status = $1,
                admin_note = $2,
                processed_by = $3,
                processed_at = NOW(),
                external_ref = $4,
                updated_at = NOW()
            WHERE id = $5
        """, new_status, request.admin_note, admin_id, request.external_ref, payout_id)
        
        logger.info(
            f"Payout {payout_id} {request.action}d by admin {admin_id}: "
            f"{existing['amount_cents']} cents"
        )
        
        return {
            "ok": True,
            "message": f"Payout {request.action}d successfully",
            "status": new_status,
        }


@admin_router.post("/{payout_id}/mark-paid")
async def admin_mark_paid(
    payout_id: str,
    external_ref: Optional[str] = None,
    current_user: dict = Depends(require_admin)
):
    """Admin: Mark an approved payout as paid."""
    admin_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        existing = await conn.fetchrow("""
            SELECT id, status FROM payout_requests WHERE id = $1
        """, payout_id)
        
        if not existing:
            raise HTTPException(status_code=404, detail="Payout not found")
        
        if existing['status'] != 'approved':
            raise HTTPException(
                status_code=400,
                detail="Only approved payouts can be marked as paid"
            )
        
        await conn.execute("""
            UPDATE payout_requests
            SET status = 'paid',
                external_ref = COALESCE($1, external_ref),
                paid_at = NOW(),
                updated_at = NOW()
            WHERE id = $2
        """, external_ref, payout_id)
        
        logger.info(f"Payout {payout_id} marked as paid by admin {admin_id}")
        
        return {"ok": True, "message": "Payout marked as paid"}


@admin_router.get("/stats")
async def admin_payout_stats(
    current_user: dict = Depends(require_admin)
):
    """Admin: Get overall payout statistics."""
    async with db_pool.acquire() as conn:
        pending_count = await conn.fetchval("""
            SELECT COUNT(*) FROM payout_requests WHERE status = 'pending'
        """) or 0
        
        pending_amount = await conn.fetchval("""
            SELECT COALESCE(SUM(amount_cents), 0) FROM payout_requests 
            WHERE status = 'pending'
        """) or 0
        
        approved_amount = await conn.fetchval("""
            SELECT COALESCE(SUM(amount_cents), 0) FROM payout_requests 
            WHERE status = 'approved'
        """) or 0
        
        total_paid = await conn.fetchval("""
            SELECT COALESCE(SUM(amount_cents), 0) FROM payout_requests 
            WHERE status = 'paid'
        """) or 0
        
        return {
            "pending_count": pending_count,
            "pending_amount_cents": pending_amount,
            "approved_amount_cents": approved_amount,
            "total_paid_cents": total_paid,
        }

