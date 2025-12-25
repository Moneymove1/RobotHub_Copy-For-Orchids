"""
Billing Service
Handles Stripe integration, checkout, subscriptions, and invoices
"""
from fastapi import FastAPI, Depends, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import asyncpg
import stripe
import os
import logging
import json

from backend.shared.middleware import get_current_user, require_admin
from backend.shared.entitlements_service import (
    EntitlementsService, EntitlementScope, EntitlementSource
)
from backend.services.auth_service.src.password_routes import (
    create_user_with_temp_password,
    send_welcome_email_with_temp_password
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Stripe configuration
stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

app = FastAPI(
    title="Billing Service",
    description="API for billing, checkout, and subscriptions",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db_pool = None


@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://robothub:robothub@localhost:5432/robothub"),
        min_size=5,
        max_size=20
    )
    logger.info("Billing service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


def get_entitlements_service():
    return EntitlementsService(db_pool)


# Request/Response Models
class CreateCheckoutRequest(BaseModel):
    product_code: str
    success_url: Optional[str] = None
    cancel_url: Optional[str] = None


class CheckoutResponse(BaseModel):
    checkout_url: str
    session_id: str


class InvoiceResponse(BaseModel):
    id: str
    invoice_number: str
    status: str
    total_cents: int
    currency: str
    issued_at: Optional[datetime]
    paid_at: Optional[datetime]
    pdf_url: Optional[str]


class SubscriptionResponse(BaseModel):
    id: str
    product_name: str
    status: str
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    amount_cents: int
    interval: str


# Routes
@app.post("/api/billing/checkout", response_model=CheckoutResponse)
async def create_checkout_session(
    request: CreateCheckoutRequest,
    current_user: dict = Depends(get_current_user)
):
    """Create a Stripe checkout session"""
    user_id = current_user['id']
    email = current_user['email']
    
    async with db_pool.acquire() as conn:
        # Get product
        product = await conn.fetchrow("""
            SELECT * FROM products WHERE code = $1 AND is_active = true
        """, request.product_code)
        
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        # Determine mode based on billing interval
        mode = "subscription" if product['billing_interval'] in ('month', 'year') else "payment"
        
        # Build line items
        line_items = [{
            "price": product['stripe_price_id'],
            "quantity": 1,
        }] if product['stripe_price_id'] else [{
            "price_data": {
                "currency": product['currency'].lower(),
                "product_data": {
                    "name": product['name'],
                    "description": product['description'] or "",
                },
                "unit_amount": product['price_cents'],
                "recurring": {
                    "interval": product['billing_interval']
                } if mode == "subscription" else None,
            },
            "quantity": 1,
        }]
        
        # Create Stripe checkout session
        try:
            session = stripe.checkout.Session.create(
                customer_email=email,
                mode=mode,
                line_items=line_items,
                success_url=request.success_url or f"{FRONTEND_URL}/checkout/success?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=request.cancel_url or f"{FRONTEND_URL}/checkout/cancel",
                metadata={
                    "user_id": user_id,
                    "product_code": request.product_code,
                },
                allow_promotion_codes=True,
            )
            
            # Create pending order
            await conn.execute("""
                INSERT INTO orders (
                    user_id, status, total_cents, currency,
                    stripe_checkout_session_id
                ) VALUES ($1, 'pending', $2, $3, $4)
            """, user_id, product['price_cents'], product['currency'], session.id)
            
            logger.info(f"Checkout session created: {session.id} for user {user_id}")
            
            return CheckoutResponse(
                checkout_url=session.url,
                session_id=session.id
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/billing/webhook")
async def stripe_webhook(
    request: Request,
    background_tasks: BackgroundTasks
):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    event_type = event["type"]
    data = event["data"]["object"]
    
    logger.info(f"Webhook received: {event_type}")
    
    if event_type == "checkout.session.completed":
        await handle_checkout_completed(data, background_tasks)
    elif event_type == "invoice.paid":
        await handle_invoice_paid(data)
    elif event_type == "invoice.payment_failed":
        await handle_invoice_failed(data)
    elif event_type == "customer.subscription.updated":
        await handle_subscription_updated(data)
    elif event_type == "customer.subscription.deleted":
        await handle_subscription_deleted(data)
    
    return {"received": True}


async def handle_checkout_completed(session, background_tasks):
    """Handle successful checkout"""
    session_id = session["id"]
    user_id = session.get("metadata", {}).get("user_id")
    product_code = session.get("metadata", {}).get("product_code")
    
    if not user_id or not product_code:
        logger.error(f"Missing metadata in checkout session {session_id}")
        return
    
    async with db_pool.acquire() as conn:
        # Update order
        await conn.execute("""
            UPDATE orders
            SET status = 'completed', completed_at = NOW(), updated_at = NOW()
            WHERE stripe_checkout_session_id = $1
        """, session_id)
        
        # Get product
        product = await conn.fetchrow(
            "SELECT * FROM products WHERE code = $1",
            product_code
        )
        
        if not product:
            logger.error(f"Product not found: {product_code}")
            return
        
        # Grant entitlements
        entitlements = product.get('entitlements_json') or []
        entitlements_service = EntitlementsService(db_pool)
        
        for scope_name in entitlements:
            try:
                scope = EntitlementScope(scope_name)
                await entitlements_service.grant_entitlement(
                    user_id=user_id,
                    scope=scope,
                    source=EntitlementSource.ORDER,
                    source_ref_id=session_id,
                )
            except ValueError:
                logger.warning(f"Unknown scope: {scope_name}")
        
        # Handle robot purchase - create user_robot
        if product['product_type'] == 'robot':
            robot_def = await conn.fetchrow(
                "SELECT id FROM robot_definitions WHERE active = true LIMIT 1"
            )
            if robot_def:
                await conn.execute("""
                    INSERT INTO user_robots (user_id, robot_definition_id, status)
                    VALUES ($1, $2, 'available')
                """, user_id, robot_def['id'])
        
        # Handle addon purchase - create user_addon
        if product['product_type'] == 'addon':
            addon_name = product_code.replace('INDICATOR_', '')
            await conn.execute("""
                INSERT INTO user_addons (user_id, addon_product_id, type, name, status)
                VALUES ($1, $2, 'indicator', $3, 'active')
            """, user_id, product['id'], addon_name)
        
        # Create invoice
        invoice_number = f"INV-{datetime.utcnow().strftime('%Y%m')}-{await conn.fetchval('SELECT nextval($1)', 'invoice_number_seq')}"
        
        await conn.execute("""
            INSERT INTO invoices (
                user_id, invoice_number, status,
                total_cents, currency, issued_at, paid_at
            ) VALUES ($1, $2, 'paid', $3, $4, NOW(), NOW())
        """, user_id, invoice_number, product['price_cents'], product['currency'])
        
        logger.info(f"Checkout completed for user {user_id}, product {product_code}")


async def handle_invoice_paid(invoice):
    """Handle paid invoice (for subscriptions)"""
    subscription_id = invoice.get("subscription")
    customer_email = invoice.get("customer_email")
    
    if subscription_id:
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE subscriptions
                SET status = 'active', updated_at = NOW()
                WHERE stripe_subscription_id = $1
            """, subscription_id)
    
    logger.info(f"Invoice paid for {customer_email}")


async def handle_invoice_failed(invoice):
    """Handle failed invoice payment"""
    subscription_id = invoice.get("subscription")
    
    if subscription_id:
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE subscriptions
                SET status = 'past_due', updated_at = NOW()
                WHERE stripe_subscription_id = $1
            """, subscription_id)
    
    logger.warning(f"Invoice payment failed for subscription {subscription_id}")


async def handle_subscription_updated(subscription):
    """Handle subscription update"""
    subscription_id = subscription["id"]
    status = subscription["status"]
    cancel_at_period_end = subscription.get("cancel_at_period_end", False)
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE subscriptions
            SET 
                status = $1,
                cancel_at_period_end = $2,
                current_period_end = to_timestamp($3),
                updated_at = NOW()
            WHERE stripe_subscription_id = $4
        """, status, cancel_at_period_end, subscription["current_period_end"], subscription_id)
    
    logger.info(f"Subscription updated: {subscription_id}")


async def handle_subscription_deleted(subscription):
    """Handle subscription cancellation"""
    subscription_id = subscription["id"]
    
    async with db_pool.acquire() as conn:
        sub = await conn.fetchrow("""
            UPDATE subscriptions
            SET status = 'canceled', ended_at = NOW(), updated_at = NOW()
            WHERE stripe_subscription_id = $1
            RETURNING user_id
        """, subscription_id)
        
        if sub:
            # Revoke related entitlements
            await conn.execute("""
                UPDATE entitlements
                SET status = 'expired', updated_at = NOW()
                WHERE source = 'subscription' AND source_ref_id = $1
            """, subscription_id)
    
    logger.info(f"Subscription canceled: {subscription_id}")


# User endpoints
@app.get("/api/billing/subscription")
async def get_subscription(
    current_user: dict = Depends(get_current_user)
):
    """Get user's active subscription"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        sub = await conn.fetchrow("""
            SELECT s.*, p.name as product_name, p.price_cents, p.billing_interval
            FROM subscriptions s
            JOIN products p ON p.id = s.product_id
            WHERE s.user_id = $1 AND s.status IN ('active', 'trialing', 'past_due')
            ORDER BY s.created_at DESC
            LIMIT 1
        """, user_id)
        
        if not sub:
            return None
        
        return {
            "id": str(sub['id']),
            "product_name": sub['product_name'],
            "status": sub['status'],
            "current_period_start": sub['current_period_start'],
            "current_period_end": sub['current_period_end'],
            "cancel_at_period_end": sub['cancel_at_period_end'],
            "amount_cents": sub['price_cents'],
            "interval": sub['billing_interval'],
        }


@app.post("/api/billing/subscription/cancel")
async def cancel_subscription(
    current_user: dict = Depends(get_current_user)
):
    """Cancel user's subscription at period end"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        sub = await conn.fetchrow("""
            SELECT stripe_subscription_id FROM subscriptions
            WHERE user_id = $1 AND status = 'active'
        """, user_id)
        
        if not sub or not sub['stripe_subscription_id']:
            raise HTTPException(status_code=404, detail="No active subscription")
        
        try:
            stripe.Subscription.modify(
                sub['stripe_subscription_id'],
                cancel_at_period_end=True
            )
            
            await conn.execute("""
                UPDATE subscriptions
                SET cancel_at_period_end = true, updated_at = NOW()
                WHERE stripe_subscription_id = $1
            """, sub['stripe_subscription_id'])
            
            return {"message": "Subscription will be canceled at period end"}
            
        except stripe.error.StripeError as e:
            raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/billing/invoices")
async def get_invoices(
    current_user: dict = Depends(get_current_user)
):
    """Get user's invoices"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        invoices = await conn.fetch("""
            SELECT id, invoice_number, status, total_cents, currency,
                   issued_at, paid_at, pdf_url
            FROM invoices
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 50
        """, user_id)
        
        return [dict(inv) for inv in invoices]


@app.get("/api/billing/invoices/{invoice_id}/download")
async def download_invoice(
    invoice_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get invoice PDF URL"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        invoice = await conn.fetchrow("""
            SELECT pdf_url FROM invoices
            WHERE id = $1 AND user_id = $2
        """, invoice_id, user_id)
        
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        
        if not invoice['pdf_url']:
            raise HTTPException(status_code=404, detail="PDF not available")
        
        return {"pdf_url": invoice['pdf_url']}


# Admin endpoints
@app.get("/api/admin/finance/stats")
async def get_finance_stats(
    current_user: dict = Depends(require_admin)
):
    """Get finance statistics for admin dashboard"""
    async with db_pool.acquire() as conn:
        stats = await conn.fetchrow("""
            SELECT
                COALESCE(SUM(total_cents) FILTER (WHERE status = 'completed'), 0) as total_revenue,
                COALESCE(SUM(total_cents) FILTER (
                    WHERE status = 'completed' 
                    AND created_at >= date_trunc('month', CURRENT_DATE)
                ), 0) as monthly_revenue,
                COUNT(*) FILTER (WHERE status = 'completed') as total_orders,
                COALESCE(AVG(total_cents) FILTER (WHERE status = 'completed'), 0) as avg_order_value
            FROM orders
        """)
        
        subscriptions = await conn.fetchrow("""
            SELECT
                COUNT(*) FILTER (WHERE status = 'active') as active_subscriptions,
                COUNT(*) FILTER (WHERE status = 'canceled' AND ended_at >= NOW() - INTERVAL '30 days') as recent_churns
            FROM subscriptions
        """)
        
        # Calculate MRR from active subscriptions
        mrr = await conn.fetchval("""
            SELECT COALESCE(SUM(p.price_cents), 0)
            FROM subscriptions s
            JOIN products p ON p.id = s.product_id
            WHERE s.status = 'active' AND p.billing_interval = 'month'
        """)
        
        return {
            "stats": {
                "total_revenue": stats['total_revenue'],
                "monthly_revenue": stats['monthly_revenue'],
                "mrr": mrr,
                "arr": mrr * 12,
                "avg_order_value": int(stats['avg_order_value']),
                "total_orders": stats['total_orders'],
                "active_subscriptions": subscriptions['active_subscriptions'],
                "churn_rate": 0,  # Would need more data to calculate
                "revenue_growth": 0,  # Would need historical data
                "ltv": 0,  # Would need more data
            },
            "by_product": [],  # Would need to aggregate
            "revenue_chart": [],  # Would need to aggregate by date
            "recent_invoices": [],
            "tax_summary": [],
        }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "billing"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)

