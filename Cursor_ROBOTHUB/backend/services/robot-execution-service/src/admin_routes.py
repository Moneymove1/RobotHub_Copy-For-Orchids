"""
Admin Routes for Robot Execution Service
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.admin_middleware import verify_admin_token

router = APIRouter(prefix="/admin/robots", tags=["admin"])

# Request/Response Models
class RobotListResponse(BaseModel):
    robots: List[dict]
    total: int
    page: int
    limit: int

# Routes
@router.get("", response_model=RobotListResponse)
async def list_all_robots(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    admin_payload: dict = Depends(verify_admin_token)
):
    """List all robots across all users with metrics"""
    try:
        # TODO: Implement actual database query with metrics
        return {
            "robots": [],
            "total": 0,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics")
async def get_robot_metrics(admin_payload: dict = Depends(verify_admin_token)):
    """Get global robot metrics"""
    try:
        # TODO: Implement actual metrics calculation
        return {
            "total_robots": 0,
            "active_robots": 0,
            "total_revenue": 0,
            "avg_win_rate": 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

