"""
Stripe Webhook Endpoint
Handles Stripe events for payments and subscriptions
"""
from fastapi import APIRouter, Request, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import stripe
import logging
import secrets
import string
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.models.entitlement import Entitlement
from app.core.security import hash_password
from app.services.email_service import email_service

router = APIRouter()
logger = logging.getLogger(__name__)

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


def generate_temp_password(length: int = 12) -> str:
    """Generate a secure temporary password"""
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Stripe webhook events.
    
    Key events:
    - checkout.session.completed: Create user account, grant entitlements
    - customer.subscription.created: Activate subscription
    - customer.subscription.deleted: Revoke access
    - invoice.payment_succeeded: Send receipt
    - invoice.payment_failed: Send dunning email
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    # Verify webhook signature
    if settings.STRIPE_WEBHOOK_SECRET:
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError as e:
            logger.error(f"Invalid payload: {e}")
            raise HTTPException(status_code=400, detail="Invalid payload")
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid signature: {e}")
            raise HTTPException(status_code=400, detail="Invalid signature")
    else:
        # Development mode - parse without verification
        import json
        event = json.loads(payload)
        logger.warning("⚠️ Webhook signature verification skipped (no secret configured)")
    
    event_type = event.get("type") if isinstance(event, dict) else event.type
    data = event.get("data", {}).get("object", {}) if isinstance(event, dict) else event.data.object
    
    logger.info(f"📩 Stripe webhook received: {event_type}")
    
    try:
        if event_type == "checkout.session.completed":
            await handle_checkout_completed(db, data)
        
        elif event_type == "customer.subscription.created":
            await handle_subscription_created(db, data)
        
        elif event_type == "customer.subscription.deleted":
            await handle_subscription_deleted(db, data)
        
        elif event_type == "invoice.payment_succeeded":
            await handle_payment_succeeded(db, data)
        
        elif event_type == "invoice.payment_failed":
            await handle_payment_failed(db, data)
        
        else:
            logger.info(f"Unhandled event type: {event_type}")
    
    except Exception as e:
        logger.error(f"Error handling {event_type}: {e}", exc_info=True)
        # Don't raise - Stripe will retry if we return non-200
    
    return {"status": "received"}


async def handle_checkout_completed(db: AsyncSession, session: dict):
    """
    Handle successful checkout.
    Creates user account and grants entitlements.
    """
    customer_email = session.get("customer_email") or session.get("customer_details", {}).get("email")
    customer_name = session.get("customer_details", {}).get("name", "Valued Customer")
    metadata = session.get("metadata", {})
    product_id = metadata.get("product_id")
    amount_total = session.get("amount_total", 0) / 100  # Convert from cents
    
    logger.info(f"✅ Checkout completed for {customer_email}")
    
    # Generate temporary password and onboarding token
    temp_password = generate_temp_password()
    onboarding_token = secrets.token_urlsafe(32)
    
    # Check if user exists
    user = await User.get_by_email(db, customer_email)
    if not user:
        user = User(
            email=customer_email,
            password_hash=hash_password(temp_password),
            first_name=customer_name.split()[0] if customer_name else "Trader",
            last_name=customer_name.split()[-1] if customer_name and len(customer_name.split()) > 1 else "Customer",
            onboarding_token=onboarding_token,
            onboarding_token_expires=datetime.utcnow() + timedelta(days=7),
            onboarding_completed=False,
            status="active"
        )
        db.add(user)
        await db.flush() # Get user id
    else:
        # Update existing user with new token
        user.onboarding_token = onboarding_token
        user.onboarding_token_expires = datetime.utcnow() + timedelta(days=7)
    
    # Grant entitlements based on product
    # Simplified logic: map product_id to scope
    # In production, use a lookup table
    scope = "signals"
    if "robot" in product_id.lower() or "slot" in product_id.lower():
        scope = "robot"
    
    entitlement = Entitlement(
        user_id=user.id,
        scope=scope,
        active=True,
        source=f"order:{product_id}",
        expires_at=datetime.utcnow() + timedelta(days=365) # Default to 1 year
    )
    db.add(entitlement)
    
    await db.commit()
    
    # Determine product name from session
    line_items = session.get("line_items", {}).get("data", [])
    product_name = "RobotTraderHub Product"
    if line_items:
        product_name = line_items[0].get("description", product_name)
    
    # Send onboarding email
    onboarding_url = f"{settings.FRONTEND_URL}/onboarding/{onboarding_token}"
    
    await email_service.send_onboarding_welcome(
        email=customer_email,
        first_name=user.first_name,
        product_name=product_name,
        onboarding_url=onboarding_url,
        temp_password=temp_password
    )
    
    logger.info(f"📧 Onboarding email sent to {customer_email}")


async def handle_subscription_created(db: AsyncSession, subscription: dict):
    """Handle new subscription activation"""
    customer_id = subscription.get("customer")
    status = subscription.get("status")
    
    logger.info(f"📋 Subscription created: {customer_id} - Status: {status}")
    
    # TODO: Activate entitlements for subscription
    # await activate_subscription_entitlements(db, customer_id, subscription)


async def handle_subscription_deleted(db: AsyncSession, subscription: dict):
    """Handle subscription cancellation"""
    customer_id = subscription.get("customer")
    
    logger.info(f"❌ Subscription deleted: {customer_id}")
    
    # TODO: Revoke entitlements
    # await revoke_subscription_entitlements(db, customer_id)


async def handle_payment_succeeded(db: AsyncSession, invoice: dict):
    """Handle successful payment - send receipt"""
    customer_email = invoice.get("customer_email")
    amount_paid = invoice.get("amount_paid", 0) / 100
    
    logger.info(f"💰 Payment succeeded: {customer_email} - ${amount_paid}")
    
    # TODO: Send payment receipt email
    # await email_service.send_payment_receipt(customer_email, amount_paid)


async def handle_payment_failed(db: AsyncSession, invoice: dict):
    """Handle failed payment - send dunning email"""
    customer_email = invoice.get("customer_email")
    
    logger.info(f"⚠️ Payment failed: {customer_email}")
    
    # TODO: Send payment failed email with retry link
    # await email_service.send_payment_failed(customer_email)


async def send_order_confirmation_email(
    email: str,
    first_name: str,
    product_name: str,
    amount: float,
    temp_password: str
):
    """Send premium order confirmation email"""
    
    login_url = "https://robottraderhub.com/login"
    if settings.APP_ENV == "development":
        login_url = "http://localhost:5173/login"
    
    subject = f"🎉 Welcome to RobotTraderHub - Order Confirmed"
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; background-color: #0f172a; font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #0f172a; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="background: linear-gradient(145deg, rgba(30, 41, 59, 0.9), rgba(15, 23, 42, 0.95)); border-radius: 24px; border: 1px solid rgba(255,255,255,0.1); overflow: hidden;">
                        
                        <!-- Header -->
                        <tr>
                            <td style="padding: 40px 40px 20px; text-align: center;">
                                <div style="font-size: 32px; font-weight: 700; background: linear-gradient(135deg, #10b981, #06b6d4); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">
                                    RobotTraderHub
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Success Icon -->
                        <tr>
                            <td style="padding: 20px; text-align: center;">
                                <div style="width: 80px; height: 80px; margin: 0 auto; background: linear-gradient(135deg, #10b981, #059669); border-radius: 50%; display: flex; align-items: center; justify-content: center; box-shadow: 0 0 40px rgba(16, 185, 129, 0.4);">
                                    <span style="font-size: 40px; line-height: 80px;">✓</span>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Welcome Message -->
                        <tr>
                            <td style="padding: 20px 40px; text-align: center;">
                                <h1 style="color: #ffffff; font-size: 28px; font-weight: 600; margin: 0 0 10px;">
                                    Welcome, {first_name}!
                                </h1>
                                <p style="color: #94a3b8; font-size: 16px; margin: 0;">
                                    Your order has been confirmed and your account is ready.
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Order Details -->
                        <tr>
                            <td style="padding: 20px 40px;">
                                <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(255,255,255,0.08); border-radius: 16px; padding: 24px;">
                                    <h3 style="color: #94a3b8; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; margin: 0 0 16px;">Order Summary</h3>
                                    
                                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px;">
                                        <span style="color: #cbd5e1;">Product</span>
                                        <span style="color: #ffffff; font-weight: 600;">{product_name}</span>
                                    </div>
                                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px;">
                                        <span style="color: #cbd5e1;">Subtotal</span>
                                        <span style="color: #ffffff;">${amount:.2f} USD</span>
                                    </div>
                                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px;">
                                        <span style="color: #cbd5e1;">Tax</span>
                                        <span style="color: #ffffff;">$0.00</span>
                                    </div>
                                    <div style="border-top: 1px solid rgba(255,255,255,0.1); padding-top: 12px; margin-top: 12px;">
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: #10b981; font-weight: 600;">Total Paid</span>
                                            <span style="color: #10b981; font-weight: 700; font-size: 20px;">${amount:.2f} USD</span>
                                        </div>
                                    </div>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- Login Credentials -->
                        <tr>
                            <td style="padding: 20px 40px;">
                                <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.15), rgba(6, 182, 212, 0.1)); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 16px; padding: 24px;">
                                    <h3 style="color: #10b981; font-size: 14px; font-weight: 600; margin: 0 0 16px;">🔐 Your Login Credentials</h3>
                                    <p style="color: #cbd5e1; margin: 0 0 8px;">
                                        <strong style="color: #94a3b8;">Email:</strong> {email}
                                    </p>
                                    <p style="color: #cbd5e1; margin: 0;">
                                        <strong style="color: #94a3b8;">Temporary Password:</strong> 
                                        <code style="background: rgba(0,0,0,0.3); padding: 4px 8px; border-radius: 4px; color: #fbbf24;">{temp_password}</code>
                                    </p>
                                    <p style="color: #64748b; font-size: 12px; margin: 12px 0 0;">
                                        Please change your password after first login.
                                    </p>
                                </div>
                            </td>
                        </tr>
                        
                        <!-- CTA Button -->
                        <tr>
                            <td style="padding: 20px 40px 40px; text-align: center;">
                                <a href="{login_url}" style="display: inline-block; background: linear-gradient(135deg, #10b981, #059669); color: #ffffff; text-decoration: none; padding: 16px 48px; border-radius: 12px; font-weight: 600; font-size: 16px; box-shadow: 0 4px 20px rgba(16, 185, 129, 0.4);">
                                    Access Your Dashboard →
                                </a>
                            </td>
                        </tr>
                        
                        <!-- Footer -->
                        <tr>
                            <td style="padding: 20px 40px 30px; text-align: center; border-top: 1px solid rgba(255,255,255,0.05);">
                                <p style="color: #64748b; font-size: 12px; margin: 0;">
                                    Questions? Reply to this email or contact support@robottraderhub.com
                                </p>
                                <p style="color: #475569; font-size: 11px; margin: 10px 0 0;">
                                    © 2024 RobotTraderHub. All rights reserved.
                                </p>
                            </td>
                        </tr>
                        
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    await email_service.send_email(email, subject, html_content)
