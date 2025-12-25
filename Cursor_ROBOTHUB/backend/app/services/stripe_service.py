"""
Stripe Service
Payment processing
"""
import logging
import stripe
from typing import Optional, Dict, Any
from app.core.config import settings
from app.models.product import Product

logger = logging.getLogger(__name__)


class StripeService:
    """Stripe payment service"""
    
    def __init__(self):
        self.api_key = settings.STRIPE_SECRET_KEY
        self.webhook_secret = settings.STRIPE_WEBHOOK_SECRET
        if self.api_key:
            stripe.api_key = self.api_key

    async def create_checkout_session(
        self,
        user_id: str,
        email: str,
        product: Product,
        discount: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create Stripe checkout session"""
        if not self.api_key:
            logger.warning("No STRIPE_SECRET_KEY - Falling back to mock checkout")
            session_id = f"mock_cs_{user_id}_{product.sku}"
            return {
                "id": session_id,
                "url": f"https://checkout.stripe.com/pay/{session_id}?mock=true",
            }
        
        try:
            # Prepare line items
            line_items = [{
                "price_data": {
                    "currency": product.currency.lower(),
                    "product_data": {
                        "name": product.name,
                        "description": product.description,
                    },
                    "unit_amount": int(product.price * 100),
                    "recurring": {"interval": product.billing_interval} if product.billing_interval else None,
                },
                "quantity": 1,
            }]

            # Create session
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=line_items,
                mode="subscription" if product.billing_interval else "payment",
                customer_email=email,
                client_reference_id=user_id,
                success_url=f"{settings.ALLOWED_ORIGINS[0]}/checkout/success?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{settings.ALLOWED_ORIGINS[0]}/checkout/cancel",
                metadata={"product_id": str(product.id), "user_id": user_id}
            )
            
            return {
                "id": session.id,
                "url": session.url,
            }
        except Exception as e:
            logger.error(f"Failed to create checkout session: {e}")
            raise

    async def verify_webhook(self, payload: bytes, sig_header: str) -> Dict[str, Any]:
        """Verify Stripe webhook signature"""
        if not self.api_key or not self.webhook_secret:
            logger.warning("Stripe credentials missing for webhook verification - parsing raw payload")
            import json
            return json.loads(payload)
        
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, self.webhook_secret
            )
            return event
        except Exception as e:
            logger.error(f"Webhook verification failed: {e}")
            raise

    async def cancel_subscription(self, subscription_id: str) -> bool:
        """Cancel Stripe subscription at period end"""
        if not self.api_key:
            logger.info(f"Mock: Subscription {subscription_id} cancelled")
            return True
        
        try:
            stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True
            )
            logger.info(f"Subscription {subscription_id} cancelled at period end")
            return True
        except Exception as e:
            logger.error(f"Failed to cancel subscription: {e}")
            raise

    async def create_customer(self, email: str, name: str) -> str:
        """Create Stripe customer"""
        if not self.api_key:
            return f"mock_cus_{email.replace('@', '_')}"
        
        try:
            customer = stripe.Customer.create(
                email=email,
                name=name
            )
            return customer.id
        except Exception as e:
            logger.error(f"Failed to create Stripe customer: {e}")
            raise

    async def get_payment_methods(self, customer_id: str) -> list:
        """Get customer payment methods"""
        if not self.api_key or customer_id.startswith("mock_"):
            return []
        
        try:
            methods = stripe.PaymentMethod.list(
                customer=customer_id,
                type="card"
            )
            return methods.data
        except Exception as e:
            logger.error(f"Failed to get payment methods: {e}")
            return []


stripe_service = StripeService()

