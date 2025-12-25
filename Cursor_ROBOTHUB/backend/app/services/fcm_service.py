"""
Firebase Cloud Messaging (FCM) Service
Mobile-first push notifications for iOS and Android
"""
import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

# Check if Firebase is available
try:
    import firebase_admin
    from firebase_admin import credentials, messaging
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False
    logger.warning("firebase-admin not installed. FCM notifications disabled.")


class NotificationType(str, Enum):
    """Notification types for categorization"""
    SIGNAL_NEW = "SIGNAL_NEW"
    TRADE_OPENED = "TRADE_OPENED"
    TRADE_CLOSED = "TRADE_CLOSED"
    DRAWDOWN_ALERT = "DRAWDOWN_ALERT"
    ROBOT_STARTED = "ROBOT_STARTED"
    ROBOT_STOPPED = "ROBOT_STOPPED"
    ROBOT_ERROR = "ROBOT_ERROR"
    PAYMENT_SUCCESS = "PAYMENT_SUCCESS"
    SUBSCRIPTION_EXPIRING = "SUBSCRIPTION_EXPIRING"
    SYSTEM_ALERT = "SYSTEM_ALERT"
    COPY_TRADE = "COPY_TRADE"


@dataclass
class PushNotification:
    """Push notification structure"""
    user_id: str
    notification_type: NotificationType
    title: str
    body: str
    data: Optional[Dict[str, str]] = None
    priority: str = "high"  # high or normal
    ttl_seconds: int = 3600  # 1 hour default
    
    def to_dict(self) -> Dict:
        return {
            "user_id": self.user_id,
            "type": self.notification_type.value,
            "title": self.title,
            "body": self.body,
            "data": self.data or {},
            "priority": self.priority,
            "ttl_seconds": self.ttl_seconds
        }


class FCMService:
    """
    Firebase Cloud Messaging Service
    Handles push notifications to iOS and Android devices
    """
    
    def __init__(self):
        self._initialized = False
        self._app = None
        
        # Try to initialize Firebase
        if FIREBASE_AVAILABLE:
            self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Initialize Firebase Admin SDK"""
        try:
            # Check if already initialized
            try:
                self._app = firebase_admin.get_app()
                self._initialized = True
                logger.info("Firebase already initialized")
                return
            except ValueError:
                pass
            
            # Get credentials path from environment
            creds_path = os.getenv("FIREBASE_CREDENTIALS_PATH")
            
            if creds_path and os.path.exists(creds_path):
                cred = credentials.Certificate(creds_path)
                self._app = firebase_admin.initialize_app(cred)
                self._initialized = True
                logger.info("Firebase initialized from credentials file")
            else:
                # Try default credentials (for GCP)
                try:
                    self._app = firebase_admin.initialize_app()
                    self._initialized = True
                    logger.info("Firebase initialized with default credentials")
                except Exception as e:
                    logger.warning(f"Firebase initialization failed: {e}")
                    
        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")
            self._initialized = False
    
    @property
    def is_available(self) -> bool:
        """Check if FCM is available and initialized"""
        return FIREBASE_AVAILABLE and self._initialized
    
    async def send_notification(
        self,
        token: str,
        notification: PushNotification
    ) -> bool:
        """
        Send push notification to a single device
        
        Args:
            token: FCM device token
            notification: PushNotification to send
            
        Returns:
            bool: True if successful
        """
        if not self.is_available:
            logger.warning("FCM not available, skipping notification")
            return False
        
        try:
            # Build message
            message = messaging.Message(
                token=token,
                notification=messaging.Notification(
                    title=notification.title,
                    body=notification.body
                ),
                data=self._prepare_data(notification),
                android=messaging.AndroidConfig(
                    priority="high" if notification.priority == "high" else "normal",
                    ttl=notification.ttl_seconds,
                    notification=messaging.AndroidNotification(
                        icon="ic_notification",
                        color="#4CAF50",
                        sound="default",
                        click_action="OPEN_TRADE_DETAILS"
                    )
                ),
                apns=messaging.APNSConfig(
                    headers={
                        "apns-priority": "10" if notification.priority == "high" else "5",
                        "apns-expiration": str(int(datetime.utcnow().timestamp()) + notification.ttl_seconds)
                    },
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(
                            alert=messaging.ApsAlert(
                                title=notification.title,
                                body=notification.body
                            ),
                            sound="default",
                            badge=1,
                            category=notification.notification_type.value
                        )
                    )
                )
            )
            
            # Send
            response = messaging.send(message)
            logger.info(f"FCM notification sent: {response}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send FCM notification: {e}")
            return False
    
    async def send_multicast(
        self,
        tokens: List[str],
        notification: PushNotification
    ) -> Dict[str, int]:
        """
        Send notification to multiple devices
        
        Args:
            tokens: List of FCM device tokens
            notification: PushNotification to send
            
        Returns:
            Dict with success_count and failure_count
        """
        if not self.is_available:
            logger.warning("FCM not available, skipping multicast")
            return {"success_count": 0, "failure_count": len(tokens)}
        
        if not tokens:
            return {"success_count": 0, "failure_count": 0}
        
        try:
            # Build multicast message
            message = messaging.MulticastMessage(
                tokens=tokens,
                notification=messaging.Notification(
                    title=notification.title,
                    body=notification.body
                ),
                data=self._prepare_data(notification),
                android=messaging.AndroidConfig(
                    priority="high" if notification.priority == "high" else "normal",
                    ttl=notification.ttl_seconds
                ),
                apns=messaging.APNSConfig(
                    headers={"apns-priority": "10"},
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(
                            alert=messaging.ApsAlert(
                                title=notification.title,
                                body=notification.body
                            ),
                            sound="default"
                        )
                    )
                )
            )
            
            # Send multicast
            response = messaging.send_multicast(message)
            
            logger.info(
                f"FCM multicast: {response.success_count} success, "
                f"{response.failure_count} failed"
            )
            
            return {
                "success_count": response.success_count,
                "failure_count": response.failure_count
            }
            
        except Exception as e:
            logger.error(f"Failed to send FCM multicast: {e}")
            return {"success_count": 0, "failure_count": len(tokens)}
    
    def _prepare_data(self, notification: PushNotification) -> Dict[str, str]:
        """Prepare data payload (all values must be strings)"""
        data = {
            "type": notification.notification_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": notification.user_id
        }
        
        if notification.data:
            for key, value in notification.data.items():
                data[key] = str(value)
        
        return data
    
    # ============== Convenience Methods ==============
    
    async def send_signal_notification(
        self,
        token: str,
        user_id: str,
        symbol: str,
        direction: str,
        confidence: float,
        entry: float,
        sl: float,
        tp: float
    ) -> bool:
        """Send new trading signal notification"""
        notification = PushNotification(
            user_id=user_id,
            notification_type=NotificationType.SIGNAL_NEW,
            title=f"📈 {direction.upper()} Signal: {symbol}",
            body=f"Entry: {entry} | SL: {sl} | TP: {tp} ({confidence:.0f}% confidence)",
            data={
                "symbol": symbol,
                "direction": direction,
                "entry": str(entry),
                "sl": str(sl),
                "tp": str(tp),
                "confidence": str(confidence),
                "action": "OPEN_SIGNAL"
            },
            priority="high"
        )
        return await self.send_notification(token, notification)
    
    async def send_trade_opened_notification(
        self,
        token: str,
        user_id: str,
        symbol: str,
        trade_type: str,
        volume: float,
        price: float
    ) -> bool:
        """Send trade opened notification"""
        notification = PushNotification(
            user_id=user_id,
            notification_type=NotificationType.TRADE_OPENED,
            title=f"✅ Trade Opened: {symbol}",
            body=f"{trade_type.upper()} {volume} lots @ {price}",
            data={
                "symbol": symbol,
                "type": trade_type,
                "volume": str(volume),
                "price": str(price),
                "action": "OPEN_TRADE"
            }
        )
        return await self.send_notification(token, notification)
    
    async def send_trade_closed_notification(
        self,
        token: str,
        user_id: str,
        symbol: str,
        profit: float
    ) -> bool:
        """Send trade closed notification"""
        emoji = "💰" if profit >= 0 else "📉"
        profit_text = f"+${profit:.2f}" if profit >= 0 else f"-${abs(profit):.2f}"
        
        notification = PushNotification(
            user_id=user_id,
            notification_type=NotificationType.TRADE_CLOSED,
            title=f"{emoji} Trade Closed: {symbol}",
            body=f"Result: {profit_text}",
            data={
                "symbol": symbol,
                "profit": str(profit),
                "action": "OPEN_HISTORY"
            }
        )
        return await self.send_notification(token, notification)
    
    async def send_drawdown_alert(
        self,
        token: str,
        user_id: str,
        drawdown_percent: float
    ) -> bool:
        """Send drawdown alert notification"""
        notification = PushNotification(
            user_id=user_id,
            notification_type=NotificationType.DRAWDOWN_ALERT,
            title="⚠️ Drawdown Alert",
            body=f"Account drawdown: {drawdown_percent:.1f}%",
            data={
                "drawdown": str(drawdown_percent),
                "action": "OPEN_ACCOUNT"
            },
            priority="high"
        )
        return await self.send_notification(token, notification)
    
    async def send_robot_status_notification(
        self,
        token: str,
        user_id: str,
        robot_id: str,
        status: str,
        message: str = ""
    ) -> bool:
        """Send robot status change notification"""
        status_emoji = {
            "started": "🟢",
            "stopped": "🔴",
            "paused": "⏸️",
            "error": "❌"
        }.get(status.lower(), "ℹ️")
        
        notification_type = {
            "started": NotificationType.ROBOT_STARTED,
            "stopped": NotificationType.ROBOT_STOPPED,
            "error": NotificationType.ROBOT_ERROR
        }.get(status.lower(), NotificationType.SYSTEM_ALERT)
        
        notification = PushNotification(
            user_id=user_id,
            notification_type=notification_type,
            title=f"{status_emoji} Robot {status.title()}",
            body=message or f"Robot status changed to {status}",
            data={
                "robot_id": robot_id,
                "status": status,
                "action": "OPEN_ROBOT"
            }
        )
        return await self.send_notification(token, notification)


# Singleton instance
fcm_service = FCMService()

