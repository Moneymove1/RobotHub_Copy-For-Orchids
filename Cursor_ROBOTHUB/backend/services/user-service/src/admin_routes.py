"""
Admin Routes for User Service
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional, List
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from user_service import UserService
from shared.admin_middleware import verify_admin_token

router = APIRouter(prefix="/admin/users", tags=["admin"])

# Request/Response Models
class UserListResponse(BaseModel):
    users: List[dict]
    total: int
    page: int
    limit: int

class UpdateUserStatusRequest(BaseModel):
    status: str

# Routes
@router.get("", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    search: Optional[str] = None,
    admin_payload: dict = Depends(verify_admin_token),
    service: UserService = Depends(lambda: UserService(None))  # Will be injected properly
):
    """List all users with pagination and filters"""
    try:
        # TODO: Implement actual database query with filters
        # For now, return empty list
        return {
            "users": [],
            "total": 0,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{user_id}")
async def get_user_detail(
    user_id: str,
    admin_payload: dict = Depends(verify_admin_token),
    service: UserService = Depends(lambda: UserService(None))
):
    """Get detailed user information"""
    try:
        user = await service.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # TODO: Add user statistics, trades, subscriptions, etc.
        return {"user": user}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{user_id}/status")
async def update_user_status(
    user_id: str,
    request: UpdateUserStatusRequest,
    admin_payload: dict = Depends(verify_admin_token),
    service: UserService = Depends(lambda: UserService(None))
):
    """Update user status (active, suspended, banned, deleted)"""
    try:
        valid_statuses = ["active", "suspended", "banned", "deleted"]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        # TODO: Implement actual database update
        return {"success": True, "message": f"User status updated to {request.status}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    admin_payload: dict = Depends(verify_admin_token),
    service: UserService = Depends(lambda: UserService(None))
):
    """Delete user (soft delete)"""
    try:
        # TODO: Implement actual soft delete
        return {"success": True, "message": "User deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

