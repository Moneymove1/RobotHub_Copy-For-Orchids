"""
Notification Service
Handles email, SMS, and push notifications
"""
import logging
import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NotificationService:
    """Service for sending notifications"""
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        sendgrid_api_key = os.getenv('SENDGRID_API_KEY')
        self.sg = sendgrid.SendGridAPIClient(api_key=sendgrid_api_key) if sendgrid_api_key else None
        self.email_from = os.getenv('EMAIL_FROM', 'noreply@robottraderhub.com')
    
    async def send_email(self, to_email: str, subject: str, content: str, html_content: str = None) -> Dict:
        """Send an email notification"""
        try:
            if not self.sg:
                logger.warning("SendGrid not configured, skipping email")
                return {'success': False, 'error': 'Email service not configured'}
            
            from_email = Email(self.email_from)
            to_email_obj = To(to_email)
            
            if html_content:
                message = Mail(from_email, to_email_obj, subject, Content("text/html", html_content))
            else:
                message = Mail(from_email, to_email_obj, subject, Content("text/plain", content))
            
            response = self.sg.send(message)
            
            # Log notification
            await self.log_notification('email', to_email, subject, 'sent' if response.status_code == 202 else 'failed')
            
            return {
                'success': response.status_code == 202,
                'status_code': response.status_code
            }
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            await self.log_notification('email', to_email, subject, 'failed')
            return {'success': False, 'error': str(e)}
    
    async def send_trade_notification(self, user_id: str, trade_data: Dict) -> Dict:
        """Send trade notification to user"""
        try:
            # Get user email
            query = text("SELECT email, first_name FROM users WHERE id = :user_id")
            result = await self.db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            subject = f"Trade {trade_data.get('status', 'updated')}: {trade_data.get('symbol', 'N/A')}"
            html_content = self._generate_trade_email_template(trade_data, user.first_name)
            
            return await self.send_email(user.email, subject, "", html_content)
            
        except Exception as e:
            logger.error(f"Error sending trade notification: {e}")
            return {'success': False, 'error': str(e)}
    
    async def send_signal_notification(self, user_id: str, signal_data: Dict) -> Dict:
        """Send signal notification to user"""
        try:
            query = text("SELECT email, first_name FROM users WHERE id = :user_id")
            result = await self.db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            subject = f"New Trading Signal: {signal_data.get('symbol', 'N/A')} - {signal_data.get('signal_type', 'N/A')}"
            html_content = self._generate_signal_email_template(signal_data, user.first_name)
            
            return await self.send_email(user.email, subject, "", html_content)
            
        except Exception as e:
            logger.error(f"Error sending signal notification: {e}")
            return {'success': False, 'error': str(e)}
    
    async def send_robot_notification(self, user_id: str, robot_data: Dict, notification_type: str) -> Dict:
        """Send robot status notification"""
        try:
            query = text("SELECT email, first_name FROM users WHERE id = :user_id")
            result = await self.db_session.execute(query, {'user_id': user_id})
            user = result.fetchone()
            
            if not user:
                return {'success': False, 'error': 'User not found'}
            
            subject = f"Robot {notification_type}: {robot_data.get('name', 'N/A')}"
            html_content = self._generate_robot_email_template(robot_data, notification_type, user.first_name)
            
            return await self.send_email(user.email, subject, "", html_content)
            
        except Exception as e:
            logger.error(f"Error sending robot notification: {e}")
            return {'success': False, 'error': str(e)}
    
    async def log_notification(self, notification_type: str, recipient: str, subject: str, status: str):
        """Log notification to database"""
        try:
            query = text("""
                INSERT INTO notifications (type, recipient, subject, status, created_at)
                VALUES (:type, :recipient, :subject, :status, NOW())
            """)
            await self.db_session.execute(query, {
                'type': notification_type,
                'recipient': recipient,
                'subject': subject,
                'status': status
            })
            await self.db_session.commit()
        except Exception as e:
            logger.error(f"Error logging notification: {e}")
            await self.db_session.rollback()
    
    def _generate_trade_email_template(self, trade_data: Dict, user_name: str) -> str:
        """Generate HTML email template for trade notifications"""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #1890ff; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f5f5f5; }}
                .trade-info {{ background-color: white; padding: 15px; margin: 10px 0; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Trade Notification</h1>
                </div>
                <div class="content">
                    <p>Hello {user_name},</p>
                    <p>Your trade has been {trade_data.get('status', 'updated')}.</p>
                    <div class="trade-info">
                        <p><strong>Symbol:</strong> {trade_data.get('symbol', 'N/A')}</p>
                        <p><strong>Direction:</strong> {trade_data.get('direction', 'N/A')}</p>
                        <p><strong>Entry Price:</strong> ${trade_data.get('entry_price', 0):.5f}</p>
                        {f'<p><strong>Exit Price:</strong> ${trade_data.get("exit_price", 0):.5f}</p>' if trade_data.get('exit_price') else ''}
                        {f'<p><strong>P&L:</strong> ${trade_data.get("pnl", 0):.2f}</p>' if trade_data.get('pnl') else ''}
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_signal_email_template(self, signal_data: Dict, user_name: str) -> str:
        """Generate HTML email template for signal notifications"""
        signal_type = signal_data.get('signal_type', 'N/A')
        color = 'green' if 'buy' in signal_type.lower() else 'red'
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: {color}; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f5f5f5; }}
                .signal-info {{ background-color: white; padding: 15px; margin: 10px 0; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>New Trading Signal</h1>
                </div>
                <div class="content">
                    <p>Hello {user_name},</p>
                    <p>A new trading signal has been generated for you.</p>
                    <div class="signal-info">
                        <p><strong>Symbol:</strong> {signal_data.get('symbol', 'N/A')}</p>
                        <p><strong>Signal Type:</strong> {signal_type.upper()}</p>
                        <p><strong>Entry Price:</strong> ${signal_data.get('entry_price', 0):.5f}</p>
                        <p><strong>Confidence:</strong> {signal_data.get('confidence_level', 0)}%</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_robot_email_template(self, robot_data: Dict, notification_type: str, user_name: str) -> str:
        """Generate HTML email template for robot notifications"""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #1890ff; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; background-color: #f5f5f5; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Robot {notification_type.title()}</h1>
                </div>
                <div class="content">
                    <p>Hello {user_name},</p>
                    <p>Your trading robot "{robot_data.get('name', 'N/A')}" has been {notification_type}.</p>
                </div>
            </div>
        </body>
        </html>
        """

