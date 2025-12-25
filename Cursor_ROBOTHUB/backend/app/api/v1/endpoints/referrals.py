"""
Referral Program Endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.referral import Referral, ReferralPayout

router = APIRouter()


# Schemas
class ReferralStatsResponse(BaseModel):
    referralCode: str
    totalReferrals: int
    activeReferrals: int
    pendingEarnings: float
    totalEarnings: float
    payoutHistory: List["PayoutResponse"]


class ReferralResponse(BaseModel):
    id: str
    email: str
    status: str
    signedUpAt: datetime
    firstPurchaseAt: Optional[datetime]
    commission: float


class PayoutResponse(BaseModel):
    id: str
    amount: float
    status: str
    method: str
    requestedAt: datetime
    processedAt: Optional[datetime]


class RequestPayoutRequest(BaseModel):
    amount: float
    method: str  # paypal, bank, crypto
    details: dict  # payment details


# Endpoints
@router.get("/stats", response_model=ReferralStatsResponse)
async def get_referral_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get referral program statistics"""
    stats = await Referral.get_stats(db, current_user.id)
    payouts = await ReferralPayout.get_by_user(db, current_user.id)
    
    return ReferralStatsResponse(
        referralCode=current_user.referral_code,
        totalReferrals=stats["total"],
        activeReferrals=stats["active"],
        pendingEarnings=stats["pending_earnings"],
        totalEarnings=stats["total_earnings"],
        payoutHistory=[
            PayoutResponse(
                id=str(p.id),
                amount=p.amount,
                status=p.status,
                method=p.method,
                requestedAt=p.requested_at,
                processedAt=p.processed_at,
            )
            for p in payouts
        ]
    )


@router.get("/referrals", response_model=List[ReferralResponse])
async def get_referrals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get list of referred users"""
    referrals = await Referral.get_by_referrer(db, current_user.id)
    
    return [
        ReferralResponse(
            id=str(r.id),
            email=r.referred_user.email[:3] + "***" + r.referred_user.email[r.referred_user.email.index("@"):],
            status=r.status,
            signedUpAt=r.created_at,
            firstPurchaseAt=r.first_purchase_at,
            commission=r.commission_earned,
        )
        for r in referrals
    ]


@router.post("/payout")
async def request_payout(
    request: RequestPayoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Request payout of referral earnings"""
    # Check minimum payout amount
    stats = await Referral.get_stats(db, current_user.id)
    if stats["pending_earnings"] < request.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient earnings for payout"
        )
    
    min_payout = 50.0  # Minimum payout amount
    if request.amount < min_payout:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Minimum payout amount is ${min_payout}"
        )
    
    # Create payout request
    payout = ReferralPayout(
        user_id=current_user.id,
        amount=request.amount,
        method=request.method,
        payment_details=request.details,
        status="pending",
    )
    db.add(payout)
    await db.commit()
    
    return {"message": "Payout request submitted", "id": str(payout.id)}

