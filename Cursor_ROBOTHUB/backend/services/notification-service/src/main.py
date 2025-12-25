"""
Notification Service
Handles email (SendGrid), push notifications, and in-app notifications
"""
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import asyncpg
import aioredis
import os
import logging
import json

# SendGrid
try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail, Email, To, Content, Attachment, FileContent, FileName, FileType
    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False

from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@robottraderhub.com")
FROM_NAME = os.getenv("FROM_NAME", "RobotTraderHub")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

app = FastAPI(
    title="Notification Service",
    description="Email and push notification service",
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
redis_client = None


@app.on_event("startup")
async def startup():
    global db_pool, redis_client
    db_pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://robothub:robothub@localhost:5432/robothub"),
        min_size=5,
        max_size=20
    )
    redis_client = await aioredis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379")
    )
    logger.info("Notification service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()
    if redis_client:
        await redis_client.close()


# Enums
class NotificationType(str, Enum):
    EMAIL = "email"
    PUSH = "push"
    IN_APP = "in_app"


class EmailTemplate(str, Enum):
    WELCOME = "welcome"
    PASSWORD_RESET = "password_reset"
    PASSWORD_CHANGED = "password_changed"
    TEMP_PASSWORD = "temp_password"
    INVOICE = "invoice"
    PAYMENT_SUCCESS = "payment_success"
    PAYMENT_FAILED = "payment_failed"
    SUBSCRIPTION_CANCELED = "subscription_canceled"
    SUBSCRIPTION_RENEWED = "subscription_renewed"
    ROBOT_ALERT = "robot_alert"
    SIGNAL_ALERT = "signal_alert"
    TRADE_EXECUTED = "trade_executed"
    SUPPORT_TICKET_UPDATE = "support_ticket_update"


# Models
class SendEmailRequest(BaseModel):
    to_email: EmailStr
    template: EmailTemplate
    data: Dict[str, Any] = {}
    attachments: Optional[List[Dict[str, str]]] = None


class CreateNotificationRequest(BaseModel):
    user_id: str
    type: NotificationType
    title: str
    message: str
    data: Dict[str, Any] = {}
    action_url: Optional[str] = None


class NotificationResponse(BaseModel):
    id: str
    type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
    action_url: Optional[str] = None


class UserNotificationPreferences(BaseModel):
    email_marketing: bool = True
    email_transactional: bool = True
    email_trade_alerts: bool = True
    push_enabled: bool = True
    push_trade_alerts: bool = True
    push_robot_status: bool = True


# Email Templates
EMAIL_TEMPLATES = {
    EmailTemplate.WELCOME: {
        "subject": "Welcome to RobotTraderHub! 🚀",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #1890ff;">Welcome to RobotTraderHub!</h1>
                <p>Hi {first_name},</p>
                <p>Thank you for joining RobotTraderHub. We're excited to have you on board!</p>
                <p>Your account has been created successfully. Here's what you can do next:</p>
                <ul>
                    <li>Complete your profile</li>
                    <li>Connect your trading account</li>
                    <li>Explore our trading signals and robots</li>
                </ul>
                <a href="{frontend_url}/dashboard" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    Go to Dashboard
                </a>
                <p style="margin-top: 24px; color: #666;">
                    If you have any questions, our support team is here to help.
                </p>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.PASSWORD_RESET: {
        "subject": "Reset Your Password - RobotTraderHub",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #1890ff;">Reset Your Password</h1>
                <p>Hi,</p>
                <p>We received a request to reset your password. Click the button below to create a new password:</p>
                <a href="{reset_url}" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    Reset Password
                </a>
                <p style="margin-top: 24px; color: #666;">
                    This link will expire in 24 hours. If you didn't request this, you can safely ignore this email.
                </p>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.TEMP_PASSWORD: {
        "subject": "Your RobotTraderHub Account is Ready! 🎉",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #1890ff;">Your Account is Ready!</h1>
                <p>Hi {first_name},</p>
                <p>Your RobotTraderHub account has been created. Here are your temporary login credentials:</p>
                <div style="background: #f5f5f5; padding: 16px; border-radius: 8px; margin: 16px 0;">
                    <p><strong>Email:</strong> {email}</p>
                    <p><strong>Temporary Password:</strong> {temp_password}</p>
                </div>
                <p>For security, please set your own password by clicking the button below:</p>
                <a href="{set_password_url}" 
                   style="display: inline-block; background: #52c41a; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    Set Your Password
                </a>
                <p style="margin-top: 24px; color: #ff4d4f;">
                    ⚠️ This temporary password will expire in 7 days.
                </p>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.PAYMENT_SUCCESS: {
        "subject": "Payment Successful - RobotTraderHub",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #52c41a;">Payment Successful! ✅</h1>
                <p>Hi {first_name},</p>
                <p>Your payment has been processed successfully.</p>
                <div style="background: #f5f5f5; padding: 16px; border-radius: 8px; margin: 16px 0;">
                    <p><strong>Product:</strong> {product_name}</p>
                    <p><strong>Amount:</strong> ${amount}</p>
                    <p><strong>Invoice #:</strong> {invoice_number}</p>
                </div>
                <p>Your purchase is now active. You can access it from your dashboard.</p>
                <a href="{frontend_url}/dashboard" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    Go to Dashboard
                </a>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.ROBOT_ALERT: {
        "subject": "🤖 Robot Alert - {robot_name}",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #fa8c16;">Robot Alert</h1>
                <p>Hi {first_name},</p>
                <p>Your robot <strong>{robot_name}</strong> has an important update:</p>
                <div style="background: #fff7e6; border-left: 4px solid #fa8c16; padding: 16px; margin: 16px 0;">
                    <p><strong>{alert_type}</strong></p>
                    <p>{alert_message}</p>
                </div>
                <a href="{frontend_url}/robot" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    View Robot Status
                </a>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.SIGNAL_ALERT: {
        "subject": "📈 New Trading Signal - {symbol}",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #1890ff;">New Trading Signal</h1>
                <p>Hi {first_name},</p>
                <p>A new trading signal has been generated:</p>
                <div style="background: #e6f7ff; border-left: 4px solid #1890ff; padding: 16px; margin: 16px 0;">
                    <p><strong>Symbol:</strong> {symbol}</p>
                    <p><strong>Direction:</strong> {direction}</p>
                    <p><strong>Entry:</strong> {entry_price}</p>
                    <p><strong>Take Profit:</strong> {take_profit}</p>
                    <p><strong>Stop Loss:</strong> {stop_loss}</p>
                </div>
                <a href="{frontend_url}/signals" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    View Signal
                </a>
                <p style="color: #666; font-size: 12px;">
                    ⚠️ Trading involves risk. Past performance is not indicative of future results.
                </p>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
    EmailTemplate.INVOICE: {
        "subject": "Invoice #{invoice_number} - RobotTraderHub",
        "html": """
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h1 style="color: #1890ff;">Invoice</h1>
                <p>Hi {first_name},</p>
                <p>Here's your invoice for your recent purchase:</p>
                <div style="background: #f5f5f5; padding: 16px; border-radius: 8px; margin: 16px 0;">
                    <p><strong>Invoice #:</strong> {invoice_number}</p>
                    <p><strong>Date:</strong> {invoice_date}</p>
                    <p><strong>Amount:</strong> ${amount}</p>
                    <p><strong>Status:</strong> {status}</p>
                </div>
                <a href="{pdf_url}" 
                   style="display: inline-block; background: #1890ff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;">
                    Download PDF
                </a>
                <p>Best regards,<br>The RobotTraderHub Team</p>
            </div>
        """
    },
}


# Email sending function
async def send_email(
    to_email: str,
    template: EmailTemplate,
    data: Dict[str, Any],
    attachments: List[Dict[str, str]] = None
) -> bool:
    """Send an email using SendGrid"""
    if not SENDGRID_AVAILABLE or not SENDGRID_API_KEY:
        logger.warning(f"[EMAIL MOCK] To: {to_email}, Template: {template.value}")
        logger.warning(f"[EMAIL MOCK] Data: {json.dumps(data)}")
        return True
    
    try:
        template_config = EMAIL_TEMPLATES.get(template)
        if not template_config:
            logger.error(f"Template not found: {template}")
            return False
        
        # Add default data
        data["frontend_url"] = FRONTEND_URL
        
        # Render template
        subject = template_config["subject"].format(**data)
        html_content = template_config["html"].format(**data)
        
        message = Mail(
            from_email=Email(FROM_EMAIL, FROM_NAME),
            to_emails=To(to_email),
            subject=subject,
            html_content=Content("text/html", html_content)
        )
        
        # Add attachments if any
        if attachments:
            for att in attachments:
                attachment = Attachment(
                    FileContent(att["content"]),
                    FileName(att["filename"]),
                    FileType(att.get("type", "application/pdf"))
                )
                message.add_attachment(attachment)
        
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        
        logger.info(f"Email sent to {to_email}, status: {response.status_code}")
        return response.status_code in (200, 201, 202)
        
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return False


# In-app notifications
async def create_in_app_notification(
    user_id: str,
    title: str,
    message: str,
    data: Dict[str, Any] = None,
    action_url: str = None
):
    """Create an in-app notification"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO notifications (user_id, title, message, data_json, action_url)
            VALUES ($1, $2, $3, $4, $5)
        """, user_id, title, message, json.dumps(data or {}), action_url)
    
    # Publish to Redis for real-time delivery
    notification = {
        "user_id": user_id,
        "title": title,
        "message": message,
        "data": data,
        "action_url": action_url,
        "created_at": datetime.utcnow().isoformat()
    }
    await redis_client.publish(f"notifications:{user_id}", json.dumps(notification))
    
    logger.info(f"In-app notification created for user {user_id}")


# API Routes
@app.post("/api/notifications/send-email")
async def api_send_email(
    request: SendEmailRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_admin)
):
    """[ADMIN] Send an email"""
    background_tasks.add_task(
        send_email,
        request.to_email,
        request.template,
        request.data,
        request.attachments
    )
    return {"message": "Email queued for sending"}


@app.post("/api/notifications/create")
async def api_create_notification(
    request: CreateNotificationRequest,
    current_user: dict = Depends(require_admin)
):
    """[ADMIN] Create a notification for a user"""
    if request.type == NotificationType.EMAIL:
        # For email, we need template
        raise HTTPException(status_code=400, detail="Use /send-email for email notifications")
    
    await create_in_app_notification(
        user_id=request.user_id,
        title=request.title,
        message=request.message,
        data=request.data,
        action_url=request.action_url
    )
    
    return {"message": "Notification created"}


@app.get("/api/notifications")
async def get_user_notifications(
    current_user: dict = Depends(get_current_user),
    unread_only: bool = False,
    limit: int = 50
):
    """Get current user's notifications"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        query = """
            SELECT id, title, message, is_read, action_url, created_at
            FROM notifications
            WHERE user_id = $1
        """
        if unread_only:
            query += " AND is_read = false"
        query += " ORDER BY created_at DESC LIMIT $2"
        
        notifications = await conn.fetch(query, user_id, limit)
        
        return [dict(n) for n in notifications]


@app.post("/api/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Mark a notification as read"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE notifications
            SET is_read = true, read_at = NOW()
            WHERE id = $1 AND user_id = $2
        """, notification_id, user_id)
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Notification not found")
        
        return {"message": "Notification marked as read"}


@app.post("/api/notifications/read-all")
async def mark_all_notifications_read(
    current_user: dict = Depends(get_current_user)
):
    """Mark all notifications as read"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE notifications
            SET is_read = true, read_at = NOW()
            WHERE user_id = $1 AND is_read = false
        """, user_id)
        
        return {"message": "All notifications marked as read"}


@app.get("/api/notifications/unread-count")
async def get_unread_count(
    current_user: dict = Depends(get_current_user)
):
    """Get count of unread notifications"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        count = await conn.fetchval("""
            SELECT COUNT(*) FROM notifications
            WHERE user_id = $1 AND is_read = false
        """, user_id)
        
        return {"count": count}


@app.get("/api/notifications/preferences")
async def get_notification_preferences(
    current_user: dict = Depends(get_current_user)
):
    """Get user's notification preferences"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        prefs = await conn.fetchrow("""
            SELECT * FROM notification_preferences WHERE user_id = $1
        """, user_id)
        
        if not prefs:
            # Return defaults
            return UserNotificationPreferences().dict()
        
        return dict(prefs)


@app.put("/api/notifications/preferences")
async def update_notification_preferences(
    preferences: UserNotificationPreferences,
    current_user: dict = Depends(get_current_user)
):
    """Update user's notification preferences"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO notification_preferences (
                user_id, email_marketing, email_transactional, email_trade_alerts,
                push_enabled, push_trade_alerts, push_robot_status
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            ON CONFLICT (user_id) DO UPDATE SET
                email_marketing = $2,
                email_transactional = $3,
                email_trade_alerts = $4,
                push_enabled = $5,
                push_trade_alerts = $6,
                push_robot_status = $7,
                updated_at = NOW()
        """, user_id, 
            preferences.email_marketing,
            preferences.email_transactional,
            preferences.email_trade_alerts,
            preferences.push_enabled,
            preferences.push_trade_alerts,
            preferences.push_robot_status
        )
        
        return {"message": "Preferences updated"}


# Internal functions for other services to call
async def send_welcome_email(user_id: str, email: str, first_name: str = None):
    """Send welcome email to new user"""
    await send_email(
        to_email=email,
        template=EmailTemplate.WELCOME,
        data={"first_name": first_name or "Trader"}
    )


async def send_password_reset_email(email: str, reset_token: str):
    """Send password reset email"""
    reset_url = f"{FRONTEND_URL}/reset-password?token={reset_token}"
    await send_email(
        to_email=email,
        template=EmailTemplate.PASSWORD_RESET,
        data={"reset_url": reset_url}
    )


async def send_temp_password_email(
    email: str,
    temp_password: str,
    set_password_token: str,
    first_name: str = None
):
    """Send temporary password email"""
    set_password_url = f"{FRONTEND_URL}/set-password?token={set_password_token}"
    await send_email(
        to_email=email,
        template=EmailTemplate.TEMP_PASSWORD,
        data={
            "first_name": first_name or "Trader",
            "email": email,
            "temp_password": temp_password,
            "set_password_url": set_password_url
        }
    )


async def send_payment_success_email(
    email: str,
    first_name: str,
    product_name: str,
    amount: float,
    invoice_number: str
):
    """Send payment success email"""
    await send_email(
        to_email=email,
        template=EmailTemplate.PAYMENT_SUCCESS,
        data={
            "first_name": first_name,
            "product_name": product_name,
            "amount": f"{amount:.2f}",
            "invoice_number": invoice_number
        }
    )


async def send_signal_alert_email(
    email: str,
    first_name: str,
    symbol: str,
    direction: str,
    entry_price: float,
    take_profit: float,
    stop_loss: float
):
    """Send trading signal alert email"""
    await send_email(
        to_email=email,
        template=EmailTemplate.SIGNAL_ALERT,
        data={
            "first_name": first_name,
            "symbol": symbol,
            "direction": direction,
            "entry_price": f"{entry_price:.5f}",
            "take_profit": f"{take_profit:.5f}",
            "stop_loss": f"{stop_loss:.5f}"
        }
    )


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "notification"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8011)
