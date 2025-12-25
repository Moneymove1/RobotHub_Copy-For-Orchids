"""
Coupon Routes - CRUD API for Discount Coupons
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'shared'))

from database import get_db_connection
from middleware import require_role, get_current_user
from logger import get_logger

router = APIRouter(prefix="/api", tags=["Coupons"])
logger = get_logger("coupon-routes")


class DiscountType(str, Enum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"


class CouponCreate(BaseModel):
    code: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = None
    discount_type: DiscountType
    discount_value: float = Field(..., gt=0)
    min_order_amount: float = Field(0, ge=0)
    max_uses: Optional[int] = Field(None, ge=1)
    max_uses_per_user: int = Field(1, ge=1)
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    applicable_products: Optional[List[str]] = None
    applicable_categories: Optional[List[str]] = None
    is_active: bool = True


class CouponUpdate(BaseModel):
    description: Optional[str] = None
    discount_type: Optional[DiscountType] = None
    discount_value: Optional[float] = Field(None, gt=0)
    min_order_amount: Optional[float] = Field(None, ge=0)
    max_uses: Optional[int] = Field(None, ge=1)
    max_uses_per_user: Optional[int] = Field(None, ge=1)
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    applicable_products: Optional[List[str]] = None
    applicable_categories: Optional[List[str]] = None
    is_active: Optional[bool] = None


class Coupon(BaseModel):
    id: str
    code: str
    description: Optional[str] = None
    discount_type: DiscountType
    discount_value: float
    min_order_amount: float
    max_uses: Optional[int] = None
    max_uses_per_user: int
    current_uses: int = 0
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    applicable_products: Optional[List[str]] = None
    applicable_categories: Optional[List[str]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CouponUsage(BaseModel):
    id: str
    coupon_id: str
    user_id: str
    order_id: str
    discount_applied: float
    used_at: datetime


class CouponValidation(BaseModel):
    valid: bool
    discount_amount: float = 0
    message: str
    coupon: Optional[Coupon] = None


# ============ Public Endpoints ============

@router.post("/coupons/validate", response_model=CouponValidation)
async def validate_coupon(
    code: str,
    order_amount: float,
    product_ids: Optional[List[str]] = None,
    current_user: dict = Depends(get_current_user)
):
    """Validate a coupon code and calculate discount"""
    conn = await get_db_connection()
    try:
        # Find coupon
        coupon = await conn.fetchrow(
            "SELECT * FROM coupons WHERE UPPER(code) = UPPER($1)",
            code
        )
        
        if not coupon:
            return CouponValidation(
                valid=False,
                message="Invalid coupon code"
            )
        
        coupon = dict(coupon)
        now = datetime.utcnow()
        
        # Check if active
        if not coupon["is_active"]:
            return CouponValidation(
                valid=False,
                message="This coupon is no longer active"
            )
        
        # Check validity dates
        if coupon["valid_from"] and coupon["valid_from"] > now:
            return CouponValidation(
                valid=False,
                message="This coupon is not yet valid"
            )
        
        if coupon["valid_until"] and coupon["valid_until"] < now:
            return CouponValidation(
                valid=False,
                message="This coupon has expired"
            )
        
        # Check max uses
        if coupon["max_uses"] and coupon["current_uses"] >= coupon["max_uses"]:
            return CouponValidation(
                valid=False,
                message="This coupon has reached its usage limit"
            )
        
        # Check user's usage
        user_usage = await conn.fetchval(
            "SELECT COUNT(*) FROM coupon_usage WHERE coupon_id = $1 AND user_id = $2",
            coupon["id"], current_user["id"]
        )
        
        if user_usage >= coupon["max_uses_per_user"]:
            return CouponValidation(
                valid=False,
                message="You have already used this coupon the maximum number of times"
            )
        
        # Check minimum order amount
        if order_amount < coupon["min_order_amount"]:
            return CouponValidation(
                valid=False,
                message=f"Minimum order amount is ${coupon['min_order_amount']:.2f}"
            )
        
        # Check applicable products
        if coupon["applicable_products"] and product_ids:
            matching = set(product_ids) & set(coupon["applicable_products"])
            if not matching:
                return CouponValidation(
                    valid=False,
                    message="This coupon is not applicable to the selected products"
                )
        
        # Calculate discount
        if coupon["discount_type"] == DiscountType.PERCENTAGE.value:
            discount = order_amount * (coupon["discount_value"] / 100)
        else:
            discount = min(coupon["discount_value"], order_amount)
        
        return CouponValidation(
            valid=True,
            discount_amount=round(discount, 2),
            message="Coupon applied successfully",
            coupon=Coupon(**coupon)
        )
    finally:
        await conn.close()


@router.post("/coupons/apply")
async def apply_coupon(
    code: str,
    order_id: str,
    order_amount: float,
    current_user: dict = Depends(get_current_user)
):
    """Apply a coupon to an order"""
    conn = await get_db_connection()
    try:
        # First validate
        validation = await validate_coupon(code, order_amount, None, current_user)
        
        if not validation.valid:
            raise HTTPException(status_code=400, detail=validation.message)
        
        coupon = await conn.fetchrow(
            "SELECT * FROM coupons WHERE UPPER(code) = UPPER($1)",
            code
        )
        coupon = dict(coupon)
        
        # Record usage
        usage_id = str(uuid.uuid4())
        await conn.execute("""
            INSERT INTO coupon_usage (id, coupon_id, user_id, order_id, discount_applied, used_at)
            VALUES ($1, $2, $3, $4, $5, $6)
        """, usage_id, coupon["id"], current_user["id"], order_id, 
            validation.discount_amount, datetime.utcnow())
        
        # Increment usage count
        await conn.execute(
            "UPDATE coupons SET current_uses = current_uses + 1, updated_at = $1 WHERE id = $2",
            datetime.utcnow(), coupon["id"]
        )
        
        logger.info(f"Coupon {code} applied to order {order_id} by user {current_user['id']}")
        
        return {
            "success": True,
            "discount_applied": validation.discount_amount,
            "final_amount": order_amount - validation.discount_amount
        }
    finally:
        await conn.close()


# ============ Admin Endpoints ============

@router.get("/admin/coupons", response_model=List[Coupon])
async def list_coupons(
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: List all coupons"""
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM coupons WHERE 1=1"
        params = []
        param_count = 1
        
        if is_active is not None:
            query += f" AND is_active = ${param_count}"
            params.append(is_active)
            param_count += 1
        
        if search:
            query += f" AND (code ILIKE ${param_count} OR description ILIKE ${param_count})"
            params.append(f"%{search}%")
            param_count += 1
        
        query += f" ORDER BY created_at DESC LIMIT ${param_count} OFFSET ${param_count + 1}"
        params.extend([limit, offset])
        
        rows = await conn.fetch(query, *params)
        return [Coupon(**dict(row)) for row in rows]
    finally:
        await conn.close()


@router.post("/admin/coupons", response_model=Coupon)
async def create_coupon(
    coupon_data: CouponCreate,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Create a new coupon"""
    conn = await get_db_connection()
    try:
        # Check if code already exists
        existing = await conn.fetchrow(
            "SELECT id FROM coupons WHERE UPPER(code) = UPPER($1)",
            coupon_data.code
        )
        if existing:
            raise HTTPException(status_code=400, detail="Coupon code already exists")
        
        coupon_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        await conn.execute("""
            INSERT INTO coupons (
                id, code, description, discount_type, discount_value,
                min_order_amount, max_uses, max_uses_per_user, current_uses,
                valid_from, valid_until, applicable_products, applicable_categories,
                is_active, created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 0, $9, $10, $11, $12, $13, $14, $15)
        """,
            coupon_id, coupon_data.code.upper(), coupon_data.description,
            coupon_data.discount_type.value, coupon_data.discount_value,
            coupon_data.min_order_amount, coupon_data.max_uses,
            coupon_data.max_uses_per_user, coupon_data.valid_from,
            coupon_data.valid_until, coupon_data.applicable_products,
            coupon_data.applicable_categories, coupon_data.is_active,
            now, now
        )
        
        logger.info(f"Admin {current_user['id']} created coupon: {coupon_data.code}")
        
        return Coupon(
            id=coupon_id,
            code=coupon_data.code.upper(),
            description=coupon_data.description,
            discount_type=coupon_data.discount_type,
            discount_value=coupon_data.discount_value,
            min_order_amount=coupon_data.min_order_amount,
            max_uses=coupon_data.max_uses,
            max_uses_per_user=coupon_data.max_uses_per_user,
            current_uses=0,
            valid_from=coupon_data.valid_from,
            valid_until=coupon_data.valid_until,
            applicable_products=coupon_data.applicable_products,
            applicable_categories=coupon_data.applicable_categories,
            is_active=coupon_data.is_active,
            created_at=now,
            updated_at=now
        )
    finally:
        await conn.close()


@router.get("/admin/coupons/{coupon_id}", response_model=Coupon)
async def get_coupon(
    coupon_id: str,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Get a specific coupon"""
    conn = await get_db_connection()
    try:
        row = await conn.fetchrow("SELECT * FROM coupons WHERE id = $1", coupon_id)
        if not row:
            raise HTTPException(status_code=404, detail="Coupon not found")
        return Coupon(**dict(row))
    finally:
        await conn.close()


@router.patch("/admin/coupons/{coupon_id}", response_model=Coupon)
async def update_coupon(
    coupon_id: str,
    update_data: CouponUpdate,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Update a coupon"""
    conn = await get_db_connection()
    try:
        existing = await conn.fetchrow("SELECT * FROM coupons WHERE id = $1", coupon_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Coupon not found")
        
        updates = []
        params = []
        param_count = 1
        
        update_dict = update_data.dict(exclude_unset=True)
        
        for key, value in update_dict.items():
            if value is not None:
                if key == "discount_type":
                    value = value.value
                updates.append(f"{key} = ${param_count}")
                params.append(value)
                param_count += 1
        
        if updates:
            updates.append(f"updated_at = ${param_count}")
            params.append(datetime.utcnow())
            param_count += 1
            
            params.append(coupon_id)
            
            query = f"UPDATE coupons SET {', '.join(updates)} WHERE id = ${param_count} RETURNING *"
            row = await conn.fetchrow(query, *params)
            
            logger.info(f"Admin {current_user['id']} updated coupon {coupon_id}")
            return Coupon(**dict(row))
        
        return Coupon(**dict(existing))
    finally:
        await conn.close()


@router.delete("/admin/coupons/{coupon_id}")
async def delete_coupon(
    coupon_id: str,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Delete a coupon"""
    conn = await get_db_connection()
    try:
        existing = await conn.fetchrow("SELECT * FROM coupons WHERE id = $1", coupon_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Coupon not found")
        
        # Check if coupon has been used
        usage_count = await conn.fetchval(
            "SELECT COUNT(*) FROM coupon_usage WHERE coupon_id = $1",
            coupon_id
        )
        
        if usage_count > 0:
            # Soft delete - just deactivate
            await conn.execute(
                "UPDATE coupons SET is_active = false, updated_at = $1 WHERE id = $2",
                datetime.utcnow(), coupon_id
            )
            logger.info(f"Admin {current_user['id']} deactivated coupon {coupon_id} (has {usage_count} uses)")
            return {"message": "Coupon deactivated (has usage history)"}
        else:
            await conn.execute("DELETE FROM coupons WHERE id = $1", coupon_id)
            logger.info(f"Admin {current_user['id']} deleted coupon {coupon_id}")
            return {"message": "Coupon deleted"}
    finally:
        await conn.close()


@router.get("/admin/coupons/{coupon_id}/usage", response_model=List[CouponUsage])
async def get_coupon_usage(
    coupon_id: str,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Get usage history for a coupon"""
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT * FROM coupon_usage 
            WHERE coupon_id = $1 
            ORDER BY used_at DESC 
            LIMIT $2 OFFSET $3
        """, coupon_id, limit, offset)
        
        return [CouponUsage(**dict(row)) for row in rows]
    finally:
        await conn.close()


@router.get("/admin/coupons/stats/summary")
async def get_coupons_stats(
    current_user: dict = Depends(require_role(["admin", "super_admin"]))
):
    """Admin: Get coupon statistics summary"""
    conn = await get_db_connection()
    try:
        stats = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total_coupons,
                COUNT(*) FILTER (WHERE is_active = true) as active_coupons,
                COUNT(*) FILTER (WHERE valid_until < NOW()) as expired_coupons,
                COALESCE(SUM(current_uses), 0) as total_uses
            FROM coupons
        """)
        
        total_discount = await conn.fetchval(
            "SELECT COALESCE(SUM(discount_applied), 0) FROM coupon_usage"
        )
        
        return {
            "total_coupons": stats["total_coupons"],
            "active_coupons": stats["active_coupons"],
            "expired_coupons": stats["expired_coupons"],
            "total_uses": stats["total_uses"],
            "total_discount_given": float(total_discount)
        }
    finally:
        await conn.close()

