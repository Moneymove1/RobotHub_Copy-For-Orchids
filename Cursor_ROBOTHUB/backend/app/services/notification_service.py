"""
Notification Service
Real-time notifications and alerts
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.core.redis import get_redis
from app.models.notification import Notification

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for managing user notifications"""
    
    def __init__(self):
        self.channel_prefix = "notifications"
    
    async def send(
        self,
        db: AsyncSession,
        user_id: str,
        notification_type: str,
        title: str,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        persist: bool = True
    ) -> Optional[Notification]:
        """Send notification to user"""
        import uuid
        
        # Persist to database
        notification = None
        if persist:
            notification = Notification(
                user_id=uuid.UUID(user_id),
                notification_type=notification_type,
                title=title,
                message=message,
                data=data,
            )
            db.add(notification)
            await db.commit()
            await db.refresh(notification)
        
        # Publish to Redis for real-time delivery
        redis = get_redis()
        if redis:
            await redis.publish(
                f"{self.channel_prefix}:{user_id}",
                json.dumps({
                    "id": str(notification.id) if notification else None,
                    "type": notification_type,
                    "title": title,
                    "message": message,
                    "data": data,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            )
        
        return notification
    
    async def send_bulk(
        self,
        db: AsyncSession,
        user_ids: List[str],
        notification_type: str,
        title: str,
        message: str,
        data: Optional[Dict[str, Any]] = None
    ) -> int:
        """Send notification to multiple users"""
        count = 0
        for user_id in user_ids:
            try:
                await self.send(db, user_id, notification_type, title, message, data)
                count += 1
            except Exception as e:
                logger.error(f"Failed to notify user {user_id}: {e}")
        return count
    
    async def notify_trade_opened(
        self,
        db: AsyncSession,
        user_id: str,
        symbol: str,
        trade_type: str,
        volume: float
    ):
        """Notify user of trade opened"""
        await self.send(
            db,
            user_id,
            "trade",
            "Trade Opened",
            f"{trade_type.upper()} {volume} lot of {symbol}",
            data={"symbol": symbol, "type": trade_type, "volume": volume}
        )
    
    async def notify_trade_closed(
        self,
        db: AsyncSession,
        user_id: str,
        symbol: str,
        profit: float
    ):
        """Notify user of trade closed"""
        profit_text = f"+${profit:.2f}" if profit >= 0 else f"-${abs(profit):.2f}"
        await self.send(
            db,
            user_id,
            "trade",
            "Trade Closed",
            f"{symbol} closed with {profit_text}",
            data={"symbol": symbol, "profit": profit}
        )
    
    async def notify_signal(
        self,
        db: AsyncSession,
        user_id: str,
        signal_type: str,
        symbol: str,
        entry: float
    ):
        """Notify user of new signal"""
        await self.send(
            db,
            user_id,
            "signal",
            "New Trading Signal",
            f"{signal_type.upper()} {symbol} @ {entry}",
            data={"type": signal_type, "symbol": symbol, "entry": entry}
        )
    
    async def notify_payment(
        self,
        db: AsyncSession,
        user_id: str,
        amount: float,
        product: str
    ):
        """Notify user of payment"""
        await self.send(
            db,
            user_id,
            "payment",
            "Payment Confirmed",
            f"Your payment of ${amount:.2f} for {product} was successful.",
            data={"amount": amount, "product": product}
        )
    
    async def notify_support_new_ticket(self, ticket):
        """Notify support team of new ticket"""
        # In production, notify support team via internal channel
        logger.info(f"New support ticket: {ticket.ticket_number}")


notification_service = NotificationService()

