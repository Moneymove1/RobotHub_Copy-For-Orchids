"""
Products Admin Routes
Full CRUD for products and packages
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
import logging
import json

from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/products", tags=["admin-products"])

# Database pool (injected from main app)
db_pool = None


def set_db_pool(pool):
    global db_pool
    db_pool = pool


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class CreateProductRequest(BaseModel):
    sku: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    type: str = Field(..., pattern="^(robot|signals|bundle|addon)$")
    category: Optional[str] = Field(None, pattern="^(trading|analysis|automation|education)$")
    price: Decimal = Field(..., ge=0)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    billing_interval: str = Field(
        default="one_time",
        pattern="^(monthly|yearly|one_time|lifetime)$"
    )
    trial_days: int = Field(default=0, ge=0, le=90)
    features: Optional[List[str]] = None
    scopes_granted: Optional[List[str]] = None
    limits: Optional[Dict[str, Any]] = None
    is_active: bool = True
    is_featured: bool = False
    display_order: int = Field(default=0, ge=0)
    stripe_product_id: Optional[str] = None
    stripe_price_id: Optional[str] = None


class UpdateProductRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, ge=0)
    trial_days: Optional[int] = Field(None, ge=0, le=90)
    features: Optional[List[str]] = None
    scopes_granted: Optional[List[str]] = None
    limits: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    display_order: Optional[int] = Field(None, ge=0)
    stripe_product_id: Optional[str] = None
    stripe_price_id: Optional[str] = None


class ProductResponse(BaseModel):
    id: str
    sku: str
    name: str
    description: Optional[str]
    type: str
    category: Optional[str]
    price: float
    currency: str
    billing_interval: str
    trial_days: int
    features: List[str]
    scopes_granted: List[str]
    limits: Dict[str, Any]
    is_active: bool
    is_featured: bool
    display_order: int
    stripe_product_id: Optional[str]
    stripe_price_id: Optional[str]
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int


# ============================================================================
# ROUTES
# ============================================================================

@router.get("", response_model=ProductListResponse)
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    type: Optional[str] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(require_admin)
):
    """List all products with filtering and pagination."""
    offset = (page - 1) * page_size
    
    async with db_pool.acquire() as conn:
        # Build query
        where_clauses = ["1=1"]
        params = []
        param_idx = 1
        
        if type:
            where_clauses.append(f"type = ${param_idx}")
            params.append(type)
            param_idx += 1
        
        if is_active is not None:
            where_clauses.append(f"is_active = ${param_idx}")
            params.append(is_active)
            param_idx += 1
        
        if search:
            where_clauses.append(f"(name ILIKE ${param_idx} OR sku ILIKE ${param_idx})")
            params.append(f"%{search}%")
            param_idx += 1
        
        where_sql = " AND ".join(where_clauses)
        
        # Count total
        count_sql = f"SELECT COUNT(*) FROM products WHERE {where_sql}"
        total = await conn.fetchval(count_sql, *params)
        
        # Fetch products
        params.extend([page_size, offset])
        fetch_sql = f"""
            SELECT 
                id, sku, name, description, type, category,
                price, currency, billing_interval, trial_days,
                features, requirements, version, changelog,
                is_active, is_featured, display_order,
                stripe_product_id, stripe_price_id,
                metadata, created_at, updated_at
            FROM products
            WHERE {where_sql}
            ORDER BY display_order ASC, created_at DESC
            LIMIT ${param_idx} OFFSET ${param_idx + 1}
        """
        rows = await conn.fetch(fetch_sql, *params)
        
        items = []
        for row in rows:
            # Extract scopes_granted and limits from metadata
            metadata = row['metadata'] or {}
            items.append(ProductResponse(
                id=str(row['id']),
                sku=row['sku'],
                name=row['name'],
                description=row['description'],
                type=row['type'],
                category=row['category'],
                price=float(row['price']),
                currency=row['currency'],
                billing_interval=row['billing_interval'],
                trial_days=row['trial_days'] or 0,
                features=row['features'] or [],
                scopes_granted=metadata.get('scopes_granted', []),
                limits=metadata.get('limits', {}),
                is_active=row['is_active'],
                is_featured=row['is_featured'],
                display_order=row['display_order'] or 0,
                stripe_product_id=row['stripe_product_id'],
                stripe_price_id=row['stripe_price_id'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
            ))
        
        return ProductListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )


@router.post("", response_model=ProductResponse, status_code=201)
async def create_product(
    request: CreateProductRequest,
    current_user: dict = Depends(require_admin)
):
    """Create a new product."""
    async with db_pool.acquire() as conn:
        # Check SKU uniqueness
        existing = await conn.fetchval(
            "SELECT id FROM products WHERE sku = $1",
            request.sku
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Product with SKU '{request.sku}' already exists"
            )
        
        # Build metadata JSON
        metadata = {
            "scopes_granted": request.scopes_granted or [],
            "limits": request.limits or {},
        }
        
        # Insert
        row = await conn.fetchrow("""
            INSERT INTO products (
                sku, name, description, type, category,
                price, currency, billing_interval, trial_days,
                features, is_active, is_featured, display_order,
                stripe_product_id, stripe_price_id, metadata
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
            RETURNING id, created_at, updated_at
        """,
            request.sku, request.name, request.description,
            request.type, request.category,
            request.price, request.currency, request.billing_interval,
            request.trial_days, request.features or [],
            request.is_active, request.is_featured, request.display_order,
            request.stripe_product_id, request.stripe_price_id,
            json.dumps(metadata),
        )
        
        logger.info(f"Product created: {request.sku} by admin {current_user['id']}")
        
        return ProductResponse(
            id=str(row['id']),
            sku=request.sku,
            name=request.name,
            description=request.description,
            type=request.type,
            category=request.category,
            price=float(request.price),
            currency=request.currency,
            billing_interval=request.billing_interval,
            trial_days=request.trial_days,
            features=request.features or [],
            scopes_granted=request.scopes_granted or [],
            limits=request.limits or {},
            is_active=request.is_active,
            is_featured=request.is_featured,
            display_order=request.display_order,
            stripe_product_id=request.stripe_product_id,
            stripe_price_id=request.stripe_price_id,
            created_at=row['created_at'],
            updated_at=row['updated_at'],
        )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    current_user: dict = Depends(require_admin)
):
    """Get a specific product by ID."""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                id, sku, name, description, type, category,
                price, currency, billing_interval, trial_days,
                features, is_active, is_featured, display_order,
                stripe_product_id, stripe_price_id,
                metadata, created_at, updated_at
            FROM products
            WHERE id = $1
        """, product_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Product not found")
        
        metadata = row['metadata'] or {}
        
        return ProductResponse(
            id=str(row['id']),
            sku=row['sku'],
            name=row['name'],
            description=row['description'],
            type=row['type'],
            category=row['category'],
            price=float(row['price']),
            currency=row['currency'],
            billing_interval=row['billing_interval'],
            trial_days=row['trial_days'] or 0,
            features=row['features'] or [],
            scopes_granted=metadata.get('scopes_granted', []),
            limits=metadata.get('limits', {}),
            is_active=row['is_active'],
            is_featured=row['is_featured'],
            display_order=row['display_order'] or 0,
            stripe_product_id=row['stripe_product_id'],
            stripe_price_id=row['stripe_price_id'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
        )


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    request: UpdateProductRequest,
    current_user: dict = Depends(require_admin)
):
    """Update a product."""
    async with db_pool.acquire() as conn:
        # Check exists
        existing = await conn.fetchrow(
            "SELECT id, metadata FROM products WHERE id = $1",
            product_id
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Build update parts
        updates = []
        params = []
        param_idx = 1
        
        if request.name is not None:
            updates.append(f"name = ${param_idx}")
            params.append(request.name)
            param_idx += 1
        
        if request.description is not None:
            updates.append(f"description = ${param_idx}")
            params.append(request.description)
            param_idx += 1
        
        if request.price is not None:
            updates.append(f"price = ${param_idx}")
            params.append(request.price)
            param_idx += 1
        
        if request.trial_days is not None:
            updates.append(f"trial_days = ${param_idx}")
            params.append(request.trial_days)
            param_idx += 1
        
        if request.features is not None:
            updates.append(f"features = ${param_idx}")
            params.append(request.features)
            param_idx += 1
        
        if request.is_active is not None:
            updates.append(f"is_active = ${param_idx}")
            params.append(request.is_active)
            param_idx += 1
        
        if request.is_featured is not None:
            updates.append(f"is_featured = ${param_idx}")
            params.append(request.is_featured)
            param_idx += 1
        
        if request.display_order is not None:
            updates.append(f"display_order = ${param_idx}")
            params.append(request.display_order)
            param_idx += 1
        
        if request.stripe_product_id is not None:
            updates.append(f"stripe_product_id = ${param_idx}")
            params.append(request.stripe_product_id)
            param_idx += 1
        
        if request.stripe_price_id is not None:
            updates.append(f"stripe_price_id = ${param_idx}")
            params.append(request.stripe_price_id)
            param_idx += 1
        
        # Handle metadata updates
        current_metadata = existing['metadata'] or {}
        if request.scopes_granted is not None:
            current_metadata['scopes_granted'] = request.scopes_granted
        if request.limits is not None:
            current_metadata['limits'] = request.limits
        
        updates.append(f"metadata = ${param_idx}")
        params.append(json.dumps(current_metadata))
        param_idx += 1
        
        # Add updated_at
        updates.append("updated_at = NOW()")
        
        # Execute update
        params.append(product_id)
        update_sql = f"""
            UPDATE products
            SET {', '.join(updates)}
            WHERE id = ${param_idx}
        """
        await conn.execute(update_sql, *params)
        
        logger.info(f"Product updated: {product_id} by admin {current_user['id']}")
        
        # Return updated product
        return await get_product(product_id, current_user)


@router.delete("/{product_id}")
async def delete_product(
    product_id: str,
    current_user: dict = Depends(require_admin)
):
    """Delete (deactivate) a product."""
    async with db_pool.acquire() as conn:
        # Check exists
        existing = await conn.fetchval(
            "SELECT id FROM products WHERE id = $1",
            product_id
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Soft delete by deactivating
        await conn.execute("""
            UPDATE products
            SET is_active = FALSE, updated_at = NOW()
            WHERE id = $1
        """, product_id)
        
        logger.info(f"Product deleted: {product_id} by admin {current_user['id']}")
        
        return {"ok": True, "message": "Product deactivated"}


@router.post("/{product_id}/duplicate", response_model=ProductResponse)
async def duplicate_product(
    product_id: str,
    new_sku: str = Query(..., min_length=2, max_length=50),
    current_user: dict = Depends(require_admin)
):
    """Duplicate a product with a new SKU."""
    async with db_pool.acquire() as conn:
        # Check source exists
        source = await conn.fetchrow(
            "SELECT * FROM products WHERE id = $1",
            product_id
        )
        if not source:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Check new SKU doesn't exist
        existing = await conn.fetchval(
            "SELECT id FROM products WHERE sku = $1",
            new_sku
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Product with SKU '{new_sku}' already exists"
            )
        
        # Create duplicate
        row = await conn.fetchrow("""
            INSERT INTO products (
                sku, name, description, type, category,
                price, currency, billing_interval, trial_days,
                features, is_active, is_featured, display_order,
                stripe_product_id, stripe_price_id, metadata
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, FALSE, FALSE, $11, NULL, NULL, $12)
            RETURNING id, created_at, updated_at
        """,
            new_sku,
            f"{source['name']} (Copy)",
            source['description'],
            source['type'],
            source['category'],
            source['price'],
            source['currency'],
            source['billing_interval'],
            source['trial_days'],
            source['features'],
            source['display_order'],
            source['metadata'],
        )
        
        metadata = source['metadata'] or {}
        
        logger.info(f"Product duplicated: {product_id} -> {new_sku} by admin {current_user['id']}")
        
        return ProductResponse(
            id=str(row['id']),
            sku=new_sku,
            name=f"{source['name']} (Copy)",
            description=source['description'],
            type=source['type'],
            category=source['category'],
            price=float(source['price']),
            currency=source['currency'],
            billing_interval=source['billing_interval'],
            trial_days=source['trial_days'] or 0,
            features=source['features'] or [],
            scopes_granted=metadata.get('scopes_granted', []),
            limits=metadata.get('limits', {}),
            is_active=False,  # Duplicates start inactive
            is_featured=False,
            display_order=source['display_order'] or 0,
            stripe_product_id=None,
            stripe_price_id=None,
            created_at=row['created_at'],
            updated_at=row['updated_at'],
        )

