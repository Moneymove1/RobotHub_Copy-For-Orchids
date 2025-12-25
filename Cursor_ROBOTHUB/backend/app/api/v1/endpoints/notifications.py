"""
Notifications Endpoints
User notifications and announcements
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.notification import Notification
from app.models.announcement import Announcement

router = APIRouter()


# Schemas
class NotificationResponse(BaseModel):
    id: str
    type: str
    title: str
    message: str
    data: Optional[dict]
    read: bool
    createdAt: datetime


class AnnouncementResponse(BaseModel):
    id: str
    title: str
    message: str
    type: str  # info, warning, promotion
    priority: int
    expiresAt: Optional[datetime]


class MarkReadRequest(BaseModel):
    notificationIds: List[str]


# Endpoints
@router.get("", response_model=List[NotificationResponse])
async def get_notifications(
    limit: int = Query(default=50, le=100),
    unreadOnly: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user notifications"""
    notifications = await Notification.get_by_user(
        db,
        user_id=current_user.id,
        limit=limit,
        unread_only=unreadOnly
    )
    
    return [
        NotificationResponse(
            id=str(n.id),
            type=n.notification_type,
            title=n.title,
            message=n.message,
            data=n.data,
            read=n.read,
            createdAt=n.created_at,
        )
        for n in notifications
    ]


@router.get("/unread-count")
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get unread notification count"""
    count = await Notification.get_unread_count(db, current_user.id)
    return {"count": count}


@router.post("/mark-read")
async def mark_read(
    request: MarkReadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark notifications as read"""
    await Notification.mark_as_read(db, current_user.id, request.notificationIds)
    return {"message": "Notifications marked as read"}


@router.post("/mark-all-read")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all notifications as read"""
    await Notification.mark_all_as_read(db, current_user.id)
    return {"message": "All notifications marked as read"}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete notification"""
    notification = await Notification.get_by_id(db, notification_id)
    
    if not notification or notification.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    await db.delete(notification)
    await db.commit()
    
    return {"message": "Notification deleted"}


@router.get("/announcements", response_model=List[AnnouncementResponse])
async def get_announcements(db: AsyncSession = Depends(get_db)):
    """Get active announcements"""
    announcements = await Announcement.get_active(db)
    
    return [
        AnnouncementResponse(
            id=str(a.id),
            title=a.title,
            message=a.message,
            type=a.announcement_type,
            priority=a.priority,
            expiresAt=a.expires_at,
        )
        for a in announcements
    ]

