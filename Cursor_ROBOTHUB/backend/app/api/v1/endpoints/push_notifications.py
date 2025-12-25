"""
Push Notification API Endpoints
FCM token management and notification triggers
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import logging

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.device_token import DeviceToken, DevicePlatform
from app.services.fcm_service import fcm_service, PushNotification, NotificationType

logger = logging.getLogger(__name__)
router = APIRouter()


# ============== Request/Response Models ==============

class RegisterTokenRequest(BaseModel):
    """Request to register a device token"""
    token: str = Field(..., description="FCM device token")
    platform: str = Field(..., description="Platform: ios, android, web")
    device_name: Optional[str] = Field(None, description="Device name")
    device_id: Optional[str] = Field(None, description="Unique device identifier")


class TokenResponse(BaseModel):
    """Response for token operations"""
    id: str
    platform: str
    device_name: Optional[str]
    is_active: bool
    created_at: str


class SendNotificationRequest(BaseModel):
    """Request to send a test notification"""
    title: str = Field(..., description="Notification title")
    body: str = Field(..., description="Notification body")
    notification_type: str = Field("SYSTEM_ALERT", description="Notification type")


# ============== Endpoints ==============

@router.post("/register", response_model=TokenResponse)
async def register_device_token(
    request: RegisterTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Register a device for push notifications
    
    Call this when the app starts or when the FCM token refreshes.
    """
    # Validate platform
    try:
        platform = DevicePlatform(request.platform.lower())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid platform: {request.platform}. Must be ios, android, or web."
        )
    
    # Check if token already exists
    query = select(DeviceToken).where(DeviceToken.token == request.token)
    result = await db.execute(query)
    existing = result.scalar_one_or_none()
    
    if existing:
        # Update existing token
        existing.user_id = str(current_user.id)
        existing.platform = platform
        existing.device_name = request.device_name
        existing.device_id = request.device_id
        existing.is_active = True
        existing.last_used = datetime.utcnow()
        
        await db.commit()
        await db.refresh(existing)
        
        logger.info(f"Updated FCM token for user {current_user.id}")
        return TokenResponse(
            id=existing.id,
            platform=existing.platform.value,
            device_name=existing.device_name,
            is_active=existing.is_active,
            created_at=existing.created_at.isoformat()
        )
    
    # Create new token
    device_token = DeviceToken(
        user_id=str(current_user.id),
        token=request.token,
        platform=platform,
        device_name=request.device_name,
        device_id=request.device_id,
        is_active=True,
        last_used=datetime.utcnow()
    )
    
    db.add(device_token)
    await db.commit()
    await db.refresh(device_token)
    
    logger.info(f"Registered new FCM token for user {current_user.id} ({platform.value})")
    
    return TokenResponse(
        id=device_token.id,
        platform=device_token.platform.value,
        device_name=device_token.device_name,
        is_active=device_token.is_active,
        created_at=device_token.created_at.isoformat()
    )


@router.delete("/unregister/{token_id}")
async def unregister_device_token(
    token_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Unregister a device from push notifications"""
    query = select(DeviceToken).where(
        DeviceToken.id == token_id,
        DeviceToken.user_id == str(current_user.id)
    )
    result = await db.execute(query)
    token = result.scalar_one_or_none()
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found"
        )
    
    await db.delete(token)
    await db.commit()
    
    logger.info(f"Unregistered FCM token {token_id} for user {current_user.id}")
    
    return {"message": "Token unregistered successfully"}


@router.get("/devices", response_model=List[TokenResponse])
async def list_devices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all registered devices for the current user"""
    query = select(DeviceToken).where(
        DeviceToken.user_id == str(current_user.id),
        DeviceToken.is_active == True
    )
    result = await db.execute(query)
    tokens = result.scalars().all()
    
    return [
        TokenResponse(
            id=t.id,
            platform=t.platform.value,
            device_name=t.device_name,
            is_active=t.is_active,
            created_at=t.created_at.isoformat()
        )
        for t in tokens
    ]


@router.post("/test")
async def send_test_notification(
    request: SendNotificationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Send a test notification to all user's devices"""
    # Get user's tokens
    query = select(DeviceToken).where(
        DeviceToken.user_id == str(current_user.id),
        DeviceToken.is_active == True
    )
    result = await db.execute(query)
    tokens = result.scalars().all()
    
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No registered devices found"
        )
    
    # Validate notification type
    try:
        notification_type = NotificationType(request.notification_type)
    except ValueError:
        notification_type = NotificationType.SYSTEM_ALERT
    
    # Send to all devices
    token_list = [t.token for t in tokens]
    
    notification = PushNotification(
        user_id=str(current_user.id),
        notification_type=notification_type,
        title=request.title,
        body=request.body,
        data={"test": "true"}
    )
    
    result = await fcm_service.send_multicast(token_list, notification)
    
    return {
        "message": "Test notification sent",
        "devices_count": len(token_list),
        "success_count": result["success_count"],
        "failure_count": result["failure_count"]
    }


@router.get("/status")
async def notification_status(
    current_user: User = Depends(get_current_user)
):
    """Get notification service status"""
    return {
        "fcm_available": fcm_service.is_available,
        "user_id": str(current_user.id)
    }

