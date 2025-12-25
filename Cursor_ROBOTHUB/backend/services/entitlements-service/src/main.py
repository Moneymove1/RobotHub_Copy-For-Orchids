"""
Entitlements API Service
REST API for managing user entitlements and permissions
"""
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import asyncpg
import os
import logging

from backend.shared.entitlements_service import (
    EntitlementsService, EntitlementScope, EntitlementSource
)
from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Entitlements Service",
    description="API for managing user entitlements and permissions",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database pool
db_pool = None


@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://robothub:robothub@localhost:5432/robothub"),
        min_size=5,
        max_size=20
    )
    logger.info("Entitlements service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


def get_entitlements_service():
    return EntitlementsService(db_pool)


# Request/Response Models
class GrantEntitlementRequest(BaseModel):
    user_id: str
    scope: str
    limits_json: Optional[Dict[str, Any]] = None
    ends_at: Optional[datetime] = None


class RevokeEntitlementRequest(BaseModel):
    entitlement_id: str


class EntitlementResponse(BaseModel):
    id: str
    scope: str
    status: str
    starts_at: datetime
    ends_at: Optional[datetime]
    limits_json: Dict[str, Any]


class CapabilitiesResponse(BaseModel):
    scopes: List[str]
    canViewSignals: bool
    canUseRobot: bool
    canUseTerminal: bool
    canAccessCommunity: bool
    canAccessSandbox: bool
    isAdmin: bool
    isVIP: bool
    maxRobots: int
    maxIndicators: int
    purchasedIndicators: List[str]
    limits: Dict[str, Any]


# Public endpoints (authenticated users)
@app.get("/api/me/entitlements")
async def get_my_entitlements(
    current_user: dict = Depends(get_current_user),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Get current user's entitlements and capabilities"""
    user_id = current_user['id']
    
    entitlements = await service.get_user_entitlements(user_id)
    addons = await service.get_user_addons(user_id)
    capabilities = await service.get_user_capabilities(user_id)
    
    return {
        "entitlements": entitlements,
        "addons": addons,
        "capabilities": capabilities
    }


@app.get("/api/me/capabilities", response_model=CapabilitiesResponse)
async def get_my_capabilities(
    current_user: dict = Depends(get_current_user),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Get current user's capabilities (simplified for UI)"""
    return await service.get_user_capabilities(current_user['id'])


# Admin endpoints
@app.get("/api/admin/entitlements")
async def admin_get_entitlements(
    user_id: Optional[str] = None,
    scope: Optional[str] = None,
    current_user: dict = Depends(require_admin),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Admin: Get entitlements with filters"""
    query = """
        SELECT e.*, u.email as user_email
        FROM entitlements e
        JOIN users u ON u.id = e.user_id
        WHERE 1=1
    """
    params = []
    
    if user_id:
        params.append(user_id)
        query += f" AND e.user_id = ${len(params)}"
    
    if scope:
        params.append(scope)
        query += f" AND e.scope = ${len(params)}"
    
    query += " ORDER BY e.created_at DESC LIMIT 100"
    
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


@app.post("/api/admin/entitlements/grant")
async def admin_grant_entitlement(
    request: GrantEntitlementRequest,
    current_user: dict = Depends(require_admin),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Admin: Grant entitlement to a user"""
    try:
        scope = EntitlementScope(request.scope)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scope. Must be one of: {[s.value for s in EntitlementScope]}"
        )
    
    result = await service.grant_entitlement(
        user_id=request.user_id,
        scope=scope,
        source=EntitlementSource.ADMIN_GRANT,
        limits_json=request.limits_json,
        ends_at=request.ends_at,
        granted_by=current_user['id']
    )
    
    return {"success": True, "entitlement": result}


@app.post("/api/admin/entitlements/revoke")
async def admin_revoke_entitlement(
    request: RevokeEntitlementRequest,
    current_user: dict = Depends(require_admin),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Admin: Revoke an entitlement"""
    success = await service.revoke_entitlement(
        entitlement_id=request.entitlement_id,
        revoked_by=current_user['id']
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Entitlement not found")
    
    return {"success": True}


@app.get("/api/admin/users/{user_id}/entitlements")
async def admin_get_user_entitlements(
    user_id: str,
    current_user: dict = Depends(require_admin),
    service: EntitlementsService = Depends(get_entitlements_service)
):
    """Admin: Get all entitlements for a specific user"""
    entitlements = await service.get_user_entitlements(user_id)
    addons = await service.get_user_addons(user_id)
    capabilities = await service.get_user_capabilities(user_id)
    limits = await service.get_user_limits(user_id)
    
    return {
        "user_id": user_id,
        "entitlements": entitlements,
        "addons": addons,
        "capabilities": capabilities,
        "limits": limits
    }


# Health check
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "entitlements"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)

