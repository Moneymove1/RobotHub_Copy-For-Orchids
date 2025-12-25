"""
Payment Service - Stripe Integration
Handles payments, subscriptions, and invoices
"""
import stripe
import os
import logging
from datetime import datetime
from typing import Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

class PaymentService:
    """Service for handling payments via Stripe"""
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
        if not stripe.api_key:
            logger.warning("STRIPE_SECRET_KEY not set")
    
    async def create_checkout_session(self, user_id: str, product_id: str, success_url: str, cancel_url: str) -> Dict:
        """Create Stripe checkout session"""
        try:
            # Get product from database
            query = text("SELECT id, name, price, currency, stripe_price_id FROM products WHERE id = :product_id")
            result = await self.db_session.execute(query, {'product_id': product_id})
            product = result.fetchone()
            
            if not product:
                return {'success': False, 'error': 'Product not found'}
            
            # Create checkout session
            session = stripe.checkout.Session.create(
                customer_email=None,  # Will be set from user data
                payment_method_types=['card'],
                line_items=[{
                    'price': product.stripe_price_id or product.price,
                    'quantity': 1,
                }],
                mode='subscription' if product.billing_interval else 'payment',
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    'user_id': user_id,
                    'product_id': str(product.id)
                }
            )
            
            return {
                'success': True,
                'session_id': session.id,
                'url': session.url
            }
            
        except Exception as e:
            logger.error(f"Error creating checkout session: {e}")
            return {'success': False, 'error': str(e)}
    
    async def handle_webhook(self, payload: bytes, signature: str) -> Dict:
        """Handle Stripe webhook events"""
        try:
            webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET')
            event = stripe.Webhook.construct_event(
                payload, signature, webhook_secret
            )
            
            # Handle different event types
            if event['type'] == 'checkout.session.completed':
                await self._handle_checkout_completed(event['data']['object'])
            elif event['type'] == 'customer.subscription.updated':
                await self._handle_subscription_updated(event['data']['object'])
            elif event['type'] == 'customer.subscription.deleted':
                await self._handle_subscription_deleted(event['data']['object'])
            elif event['type'] == 'invoice.payment_succeeded':
                await self._handle_payment_succeeded(event['data']['object'])
            elif event['type'] == 'invoice.payment_failed':
                await self._handle_payment_failed(event['data']['object'])
            
            return {'success': True, 'processed': event['type']}
            
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _handle_checkout_completed(self, session: Dict):
        """Handle successful checkout"""
        user_id = session['metadata'].get('user_id')
        product_id = session['metadata'].get('product_id')
        
        # Create subscription or order based on product type
        query = text("""
            INSERT INTO subscriptions (user_id, product_id, status, current_period_start, current_period_end, stripe_subscription_id)
            VALUES (:user_id, :product_id, 'active', NOW(), NOW() + INTERVAL '1 month', :stripe_subscription_id)
        """)
        # Implementation depends on session mode (subscription vs one-time)
        await self.db_session.execute(query, {
            'user_id': user_id,
            'product_id': product_id,
            'stripe_subscription_id': session.get('subscription')
        })
        await self.db_session.commit()
    
    async def _handle_subscription_updated(self, subscription: Dict):
        """Handle subscription update"""
        # Update subscription in database
        query = text("""
            UPDATE subscriptions
            SET status = :status, current_period_end = :current_period_end, updated_at = NOW()
            WHERE stripe_subscription_id = :stripe_subscription_id
        """)
        await self.db_session.execute(query, {
            'status': subscription['status'],
            'current_period_end': datetime.fromtimestamp(subscription['current_period_end']),
            'stripe_subscription_id': subscription['id']
        })
        await self.db_session.commit()
    
    async def _handle_subscription_deleted(self, subscription: Dict):
        """Handle subscription cancellation"""
        query = text("""
            UPDATE subscriptions
            SET status = 'canceled', canceled_at = NOW(), updated_at = NOW()
            WHERE stripe_subscription_id = :stripe_subscription_id
        """)
        await self.db_session.execute(query, {
            'stripe_subscription_id': subscription['id']
        })
        await self.db_session.commit()
    
    async def _handle_payment_succeeded(self, invoice: Dict):
        """Handle successful payment"""
        # Create order record
        # Implementation here
        pass
    
    async def _handle_payment_failed(self, invoice: Dict):
        """Handle failed payment"""
        # Update subscription status
        query = text("""
            UPDATE subscriptions
            SET status = 'past_due', updated_at = NOW()
            WHERE stripe_subscription_id = :stripe_subscription_id
        """)
        await self.db_session.execute(query, {
            'stripe_subscription_id': invoice.get('subscription')
        })
        await self.db_session.commit()

