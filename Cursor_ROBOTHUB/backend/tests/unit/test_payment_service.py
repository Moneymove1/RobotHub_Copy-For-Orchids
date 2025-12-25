"""
Unit tests for Payment Service.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import uuid

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))


class TestPaymentService:
    """Tests for payment service."""

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_create_checkout_session(self, mock_db_session, mock_redis_client, sample_user):
        """Test creating a Stripe checkout session."""
        from services.payment_service.src.payment_service import PaymentService
        
        with patch('stripe.checkout.Session.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id='cs_test_123',
                url='https://checkout.stripe.com/test'
            )
            
            service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
            
            result = await service.create_checkout_session(
                user_id=sample_user['id'],
                product_id=str(uuid.uuid4()),
                success_url='https://example.com/success',
                cancel_url='https://example.com/cancel'
            )
            
            assert result['success'] is True
            assert 'checkout_url' in result

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_get_user_subscriptions(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_subscription):
        """Test retrieving user subscriptions."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(sample_subscription)])
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_user_subscriptions(sample_user['id'])
        
        assert len(result) == 1
        assert result[0]['status'] == 'active'

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_cancel_subscription(self, mock_db_session, mock_redis_client, sample_subscription):
        """Test canceling a subscription."""
        from services.payment_service.src.payment_service import PaymentService
        
        with patch('stripe.Subscription.modify') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id=sample_subscription['stripe_subscription_id'],
                cancel_at_period_end=True
            )
            
            service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
            
            result = await service.cancel_subscription(sample_subscription['id'])
            
            assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_get_payment_history(self, mock_db_session, mock_redis_client, create_mock_row, sample_user, sample_payment):
        """Test retrieving payment history."""
        from services.payment_service.src.payment_service import PaymentService
        
        payments = [sample_payment, {**sample_payment, 'id': str(uuid.uuid4()), 'amount': 8000.00}]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=[create_mock_row(p) for p in payments])
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_payment_history(sample_user['id'])
        
        assert len(result) == 2

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_process_webhook_invoice_paid(self, mock_db_session, mock_redis_client, create_mock_row, sample_subscription):
        """Test processing Stripe webhook for invoice paid."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_subscription))
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        event = {
            'type': 'invoice.paid',
            'data': {
                'object': {
                    'subscription': sample_subscription['stripe_subscription_id'],
                    'amount_paid': 15000,
                    'customer': 'cus_123',
                }
            }
        }
        
        result = await service.process_webhook(event)
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_process_webhook_subscription_canceled(self, mock_db_session, mock_redis_client, create_mock_row, sample_subscription):
        """Test processing Stripe webhook for subscription canceled."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_subscription))
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        event = {
            'type': 'customer.subscription.deleted',
            'data': {
                'object': {
                    'id': sample_subscription['stripe_subscription_id'],
                    'status': 'canceled',
                }
            }
        }
        
        result = await service.process_webhook(event)
        
        assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_refund_payment(self, mock_db_session, mock_redis_client, create_mock_row, sample_payment):
        """Test refunding a payment."""
        from services.payment_service.src.payment_service import PaymentService
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=create_mock_row(sample_payment))
        )
        
        with patch('stripe.Refund.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id='re_123',
                status='succeeded'
            )
            
            service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
            
            result = await service.refund_payment(sample_payment['id'])
            
            assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_get_subscription_statistics(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test getting subscription statistics (admin)."""
        from services.payment_service.src.payment_service import PaymentService
        
        stats_row = create_mock_row({
            'total_subscriptions': 500,
            'active_subscriptions': 400,
            'canceled_subscriptions': 100,
            'mrr': 60000.00,
            'churn_rate': 5.0,
        })
        
        mock_db_session.execute.return_value = MagicMock(
            fetchone=MagicMock(return_value=stats_row)
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_subscription_statistics()
        
        assert result['total_subscriptions'] == 500
        assert result['mrr'] == 60000.00

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_get_revenue_report(self, mock_db_session, mock_redis_client, create_mock_row):
        """Test getting revenue report."""
        from services.payment_service.src.payment_service import PaymentService
        
        revenue_data = [
            create_mock_row({'month': '2024-01', 'revenue': 50000.00}),
            create_mock_row({'month': '2024-02', 'revenue': 55000.00}),
            create_mock_row({'month': '2024-03', 'revenue': 60000.00}),
        ]
        
        mock_db_session.execute.return_value = MagicMock(
            fetchall=MagicMock(return_value=revenue_data)
        )
        
        service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
        
        result = await service.get_revenue_report(period_months=3)
        
        assert len(result) == 3
        assert result[2]['revenue'] == 60000.00

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_update_payment_method(self, mock_db_session, mock_redis_client, sample_user):
        """Test updating payment method."""
        from services.payment_service.src.payment_service import PaymentService
        
        with patch('stripe.PaymentMethod.attach') as mock_attach:
            with patch('stripe.Customer.modify') as mock_modify:
                mock_attach.return_value = MagicMock(id='pm_123')
                mock_modify.return_value = MagicMock()
                
                service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
                
                result = await service.update_payment_method(
                    user_id=sample_user['id'],
                    payment_method_id='pm_new_123'
                )
                
                assert result['success'] is True

    @pytest.mark.unit
    @pytest.mark.payment
    async def test_validate_coupon(self, mock_db_session, mock_redis_client):
        """Test coupon validation."""
        from services.payment_service.src.payment_service import PaymentService
        
        with patch('stripe.Coupon.retrieve') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id='SAVE20',
                valid=True,
                percent_off=20,
            )
            
            service = PaymentService(db_session=mock_db_session, redis_client=mock_redis_client)
            
            result = await service.validate_coupon('SAVE20')
            
            assert result['valid'] is True
            assert result['percent_off'] == 20

