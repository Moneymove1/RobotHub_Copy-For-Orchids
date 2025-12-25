"""
Billing Endpoints
Products, Subscriptions, Payments
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.product import Product
from app.models.subscription import Subscription
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.services.stripe_service import stripe_service
from app.services.entitlement_service import entitlement_service
from app.services.audit_service import audit_service

router = APIRouter()


# Schemas
class ProductResponse(BaseModel):
    id: str
    sku: str
    name: str
    description: str
    price: float
    currency: str
    type: str  # one_time, subscription
    billingInterval: Optional[str]
    features: List[str]
    scopes: List[str]
    popular: bool
    active: bool


class SubscriptionResponse(BaseModel):
    id: str
    productId: str
    productName: str
    status: str
    currentPeriodStart: datetime
    currentPeriodEnd: datetime
    cancelAtPeriodEnd: bool


class InvoiceResponse(BaseModel):
    id: str
    invoiceNumber: str
    amount: float
    currency: str
    status: str
    dueDate: datetime
    paidAt: Optional[datetime]
    downloadUrl: Optional[str]


class CreateCheckoutRequest(BaseModel):
    productId: str
    couponCode: Optional[str] = None


class CheckoutResponse(BaseModel):
    checkoutUrl: str
    sessionId: str


class ApplyCouponRequest(BaseModel):
    couponCode: str


class CouponResponse(BaseModel):
    valid: bool
    discount: Optional[float]
    discountType: Optional[str]
    message: str


# Endpoints
@router.get("/products", response_model=List[ProductResponse])
async def get_products(db: AsyncSession = Depends(get_db)):
    """Get all active products"""
    products = await Product.get_active(db)
    
    return [
        ProductResponse(
            id=str(p.id),
            sku=p.sku,
            name=p.name,
            description=p.description,
            price=p.price,
            currency=p.currency,
            type=p.product_type,
            billingInterval=p.billing_interval,
            features=p.features or [],
            scopes=p.scopes or [],
            popular=p.popular,
            active=p.active,
        )
        for p in products
    ]


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get product details"""
    product = await Product.get_by_id(db, product_id)
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return ProductResponse(
        id=str(product.id),
        sku=product.sku,
        name=product.name,
        description=product.description,
        price=product.price,
        currency=product.currency,
        type=product.product_type,
        billingInterval=product.billing_interval,
        features=product.features or [],
        scopes=product.scopes or [],
        popular=product.popular,
        active=product.active,
    )


@router.post("/checkout", response_model=CheckoutResponse)
async def create_checkout(
    request: CreateCheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create checkout session"""
    product = await Product.get_by_id(db, request.productId)
    
    if not product or not product.active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found or inactive"
        )
    
    # Check for coupon
    discount = None
    if request.couponCode:
        from app.models.coupon import Coupon
        coupon = await Coupon.get_by_code(db, request.couponCode)
        if coupon and coupon.is_valid():
            discount = {
                "type": coupon.discount_type,
                "value": coupon.discount_value
            }
    
    # Create Stripe checkout session
    try:
        checkout = await stripe_service.create_checkout_session(
            user_id=str(current_user.id),
            email=current_user.email,
            product=product,
            discount=discount,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create checkout: {str(e)}"
        )
    
    return CheckoutResponse(
        checkoutUrl=checkout["url"],
        sessionId=checkout["id"],
    )


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = await stripe_service.verify_webhook(payload, sig_header)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Webhook verification failed: {str(e)}"
        )
    
    # Handle event types
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        await handle_checkout_completed(db, session)
    elif event["type"] == "invoice.paid":
        invoice = event["data"]["object"]
        await handle_invoice_paid(db, invoice)
    elif event["type"] == "customer.subscription.updated":
        subscription = event["data"]["object"]
        await handle_subscription_updated(db, subscription)
    elif event["type"] == "customer.subscription.deleted":
        subscription = event["data"]["object"]
        await handle_subscription_deleted(db, subscription)
    
    return {"received": True}


async def handle_checkout_completed(db: AsyncSession, session: Dict[str, Any]):
    """Handle successful checkout"""
    user_id = session.get("client_reference_id")
    product_id = session.get("metadata", {}).get("product_id")
    
    if user_id and product_id:
        product = await Product.get_by_id(db, product_id)
        if product:
            # Grant entitlements
            for scope in product.scopes:
                await entitlement_service.grant(
                    db,
                    user_id=user_id,
                    scope=scope,
                    source=f"purchase:{product.sku}",
                    duration_days=30 if product.product_type == "subscription" else 36500
                )


async def handle_invoice_paid(db: AsyncSession, stripe_invoice: Dict[str, Any]):
    """Handle paid invoice"""
    # Update or create invoice record
    pass


async def handle_subscription_updated(db: AsyncSession, stripe_sub: Dict[str, Any]):
    """Handle subscription update"""
    pass


async def handle_subscription_deleted(db: AsyncSession, stripe_sub: Dict[str, Any]):
    """Handle subscription cancellation"""
    pass


@router.get("/subscriptions", response_model=List[SubscriptionResponse])
async def get_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's subscriptions"""
    subs = await Subscription.get_by_user(db, current_user.id)
    
    return [
        SubscriptionResponse(
            id=str(s.id),
            productId=str(s.product_id),
            productName=s.product.name,
            status=s.status,
            currentPeriodStart=s.current_period_start,
            currentPeriodEnd=s.current_period_end,
            cancelAtPeriodEnd=s.cancel_at_period_end,
        )
        for s in subs
    ]


@router.post("/subscriptions/{subscription_id}/cancel")
async def cancel_subscription(
    subscription_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel subscription at period end"""
    sub = await Subscription.get_by_id(db, subscription_id)
    
    if not sub or sub.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found"
        )
    
    # Cancel in Stripe
    await stripe_service.cancel_subscription(sub.stripe_subscription_id)
    
    sub.cancel_at_period_end = True
    await db.commit()
    
    return {"message": "Subscription will be canceled at period end"}


@router.get("/invoices", response_model=List[InvoiceResponse])
async def get_invoices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's invoices"""
    invoices = await Invoice.get_by_user(db, current_user.id)
    
    return [
        InvoiceResponse(
            id=str(i.id),
            invoiceNumber=i.invoice_number,
            amount=i.amount,
            currency=i.currency,
            status=i.status,
            dueDate=i.due_date,
            paidAt=i.paid_at,
            downloadUrl=i.pdf_url,
        )
        for i in invoices
    ]


@router.post("/coupon/validate", response_model=CouponResponse)
async def validate_coupon(
    request: ApplyCouponRequest,
    db: AsyncSession = Depends(get_db)
):
    """Validate coupon code"""
    from app.models.coupon import Coupon
    coupon = await Coupon.get_by_code(db, request.couponCode)
    
    if not coupon:
        return CouponResponse(
            valid=False,
            discount=None,
            discountType=None,
            message="Invalid coupon code"
        )
    
    if not coupon.is_valid():
        return CouponResponse(
            valid=False,
            discount=None,
            discountType=None,
            message="Coupon has expired or reached usage limit"
        )
    
    return CouponResponse(
        valid=True,
        discount=coupon.discount_value,
        discountType=coupon.discount_type,
        message=f"Coupon applied: {coupon.description}"
    )

