"""
Admin Routes for Analytics Service
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.admin_middleware import verify_admin_token

router = APIRouter(prefix="/admin/analytics", tags=["admin"])

# Response Models
class AdminMetricsResponse(BaseModel):
    total_users: int
    active_users: int
    total_revenue: float
    monthly_revenue: float
    active_subscriptions: int
    total_robots: int
    active_robots: int

# Routes
@router.get("/metrics", response_model=AdminMetricsResponse)
async def get_admin_metrics(admin_payload: dict = Depends(verify_admin_token)):
    """Get admin dashboard metrics"""
    try:
        # TODO: Implement actual metrics calculation from database
        return {
            "total_users": 0,
            "active_users": 0,
            "total_revenue": 0.0,
            "monthly_revenue": 0.0,
            "active_subscriptions": 0,
            "total_robots": 0,
            "active_robots": 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/subscriptions")
async def get_subscription_stats(admin_payload: dict = Depends(verify_admin_token)):
    """Get subscription statistics"""
    try:
        # TODO: Implement actual statistics
        return {
            "active": 0,
            "canceled": 0,
            "past_due": 0,
            "churn_rate": 0.0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

