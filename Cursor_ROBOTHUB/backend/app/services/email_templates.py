"""
Email Templates Service
Handles email rendering and sending for various notifications
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Template directory
TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "emails"


class EmailTemplateService:
    """Service for rendering and sending email templates"""
    
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(str(TEMPLATE_DIR)),
            autoescape=select_autoescape(['html', 'xml'])
        )
        
        # Base context for all emails
        self.base_context = {
            "site_name": "RobotTraderHub",
            "site_url": settings.FRONTEND_URL,
            "support_email": "support@robottraderhub.com",
            "current_year": datetime.now().year,
            "privacy_link": f"{settings.FRONTEND_URL}/privacy",
            "terms_link": f"{settings.FRONTEND_URL}/terms",
            "unsubscribe_link": f"{settings.FRONTEND_URL}/unsubscribe",
        }
    
    def render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Render an email template with context
        
        Args:
            template_name: Name of template file (e.g., 'purchase_confirmation.html')
            context: Dictionary of template variables
            
        Returns:
            Rendered HTML string
        """
        try:
            template = self.env.get_template(template_name)
            full_context = {**self.base_context, **context}
            return template.render(**full_context)
        except Exception as e:
            logger.error(f"Failed to render template {template_name}: {e}")
            raise
    
    def get_purchase_confirmation_email(
        self,
        user_name: str,
        user_email: str,
        product_name: str,
        product_price: float,
        total_amount: float,
        order_id: str,
        setup_token: str,
        coupon_code: Optional[str] = None,
        discount_amount: float = 0,
    ) -> Dict[str, str]:
        """
        Generate purchase confirmation email
        
        Returns:
            Dictionary with 'subject' and 'html' keys
        """
        setup_link = f"{settings.FRONTEND_URL}/set-password?token={setup_token}"
        
        context = {
            "user_name": user_name,
            "user_email": user_email,
            "product_name": product_name,
            "product_price": product_price,
            "total_amount": total_amount,
            "order_id": order_id,
            "setup_link": setup_link,
            "coupon_code": coupon_code,
            "discount_amount": discount_amount,
        }
        
        html = self.render_template("purchase_confirmation.html", context)
        
        return {
            "subject": f"🎉 Welcome to RobotTraderHub - Order #{order_id}",
            "html": html,
            "to": user_email,
        }
    
    def get_welcome_email(self, user_name: str, user_email: str) -> Dict[str, str]:
        """Generate welcome email for new users"""
        context = {
            "user_name": user_name,
            "user_email": user_email,
        }
        
        # Simple welcome email without template for now
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: #fff; padding: 40px; border-radius: 10px;">
                <h1 style="color: #10b981;">Welcome to RobotTraderHub!</h1>
                <p>Hi {user_name},</p>
                <p>Welcome to RobotTraderHub! We're excited to have you on board.</p>
                <p>Your account has been created successfully. You can now log in and explore our platform.</p>
                <a href="{settings.FRONTEND_URL}/login" 
                   style="display: inline-block; background: #10b981; color: #fff; padding: 12px 30px; 
                          text-decoration: none; border-radius: 6px; margin-top: 20px;">
                    Login to Your Account
                </a>
                <p style="margin-top: 30px; color: #666;">
                    If you have any questions, don't hesitate to reach out to our support team.
                </p>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        </body>
        </html>
        """
        
        return {
            "subject": "Welcome to RobotTraderHub! 🤖",
            "html": html,
            "to": user_email,
        }
    
    def get_password_reset_email(
        self, 
        user_name: str, 
        user_email: str, 
        reset_token: str
    ) -> Dict[str, str]:
        """Generate password reset email"""
        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: #fff; padding: 40px; border-radius: 10px;">
                <h1 style="color: #0f172a;">Password Reset Request</h1>
                <p>Hi {user_name},</p>
                <p>We received a request to reset your password. Click the button below to create a new password:</p>
                <a href="{reset_link}" 
                   style="display: inline-block; background: #10b981; color: #fff; padding: 12px 30px; 
                          text-decoration: none; border-radius: 6px; margin: 20px 0;">
                    Reset Password
                </a>
                <p style="color: #666; font-size: 14px;">
                    This link will expire in 1 hour. If you didn't request this, please ignore this email.
                </p>
                <p style="margin-top: 30px;">Best regards,<br>The RobotTraderHub Team</p>
            </div>
        </body>
        </html>
        """
        
        return {
            "subject": "Reset Your Password - RobotTraderHub",
            "html": html,
            "to": user_email,
        }
    
    def get_2fa_enabled_email(self, user_name: str, user_email: str) -> Dict[str, str]:
        """Notification email when 2FA is enabled"""
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: #fff; padding: 40px; border-radius: 10px;">
                <h1 style="color: #10b981;">🔒 Two-Factor Authentication Enabled</h1>
                <p>Hi {user_name},</p>
                <p>Two-factor authentication has been successfully enabled on your account.</p>
                <p>Your account is now more secure. You'll need to enter a verification code from your 
                   authenticator app each time you log in.</p>
                <div style="background: #fef3c7; border: 1px solid #f59e0b; padding: 15px; border-radius: 6px; margin: 20px 0;">
                    <strong>⚠️ Important:</strong> Make sure you've saved your backup codes in a safe place. 
                    You'll need them if you lose access to your authenticator app.
                </div>
                <p>If you didn't make this change, please contact support immediately.</p>
                <p style="margin-top: 30px;">Best regards,<br>The RobotTraderHub Team</p>
            </div>
        </body>
        </html>
        """
        
        return {
            "subject": "2FA Enabled on Your Account - RobotTraderHub",
            "html": html,
            "to": user_email,
        }
    
    def get_trade_alert_email(
        self,
        user_name: str,
        user_email: str,
        trade_type: str,
        symbol: str,
        volume: float,
        price: float,
        profit: Optional[float] = None,
    ) -> Dict[str, str]:
        """Trade notification email"""
        profit_text = ""
        if profit is not None:
            profit_color = "#10b981" if profit >= 0 else "#ef4444"
            profit_sign = "+" if profit >= 0 else ""
            profit_text = f'<p style="font-size: 20px; color: {profit_color};">{profit_sign}${profit:.2f}</p>'
        
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: #fff; padding: 40px; border-radius: 10px;">
                <h1 style="color: #0f172a;">Trade Alert 📈</h1>
                <p>Hi {user_name},</p>
                <div style="background: #f8fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>Type:</strong> {trade_type}</p>
                    <p style="margin: 10px 0;"><strong>Symbol:</strong> {symbol}</p>
                    <p style="margin: 10px 0;"><strong>Volume:</strong> {volume}</p>
                    <p style="margin: 0;"><strong>Price:</strong> {price}</p>
                    {profit_text}
                </div>
                <a href="{settings.FRONTEND_URL}/trades" 
                   style="display: inline-block; background: #10b981; color: #fff; padding: 12px 30px; 
                          text-decoration: none; border-radius: 6px;">
                    View Trade Details
                </a>
                <p style="margin-top: 30px; color: #666; font-size: 12px;">
                    You can manage your notification preferences in your account settings.
                </p>
            </div>
        </body>
        </html>
        """
        
        return {
            "subject": f"Trade Alert: {trade_type} {symbol} @ {price}",
            "html": html,
            "to": user_email,
        }


# Singleton instance
email_template_service = EmailTemplateService()


def get_email_template_service() -> EmailTemplateService:
    """Get the email template service instance"""
    return email_template_service

