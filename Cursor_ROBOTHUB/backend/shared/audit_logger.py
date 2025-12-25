"""
Audit Logger
Logs all admin actions and sensitive operations
"""
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import json

logger = logging.getLogger(__name__)


class AuditLogger:
    """Audit logger for tracking sensitive operations"""
    
    def __init__(self, db_session: AsyncSession = None):
        self.db_session = db_session
    
    async def log_action(
        self,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log an audit action
        
        Args:
            user_id: User performing the action
            action: Action type (create, update, delete, login, logout, status_change, etc.)
            resource_type: Type of resource (user, robot, subscription, trade, etc.)
            resource_id: ID of the resource (optional)
            ip_address: IP address of the user
            user_agent: User agent string
            metadata: Additional metadata as dictionary
        """
        try:
            if self.db_session:
                query = text("""
                    INSERT INTO audit_logs (
                        user_id, action, resource_type, resource_id,
                        ip_address, user_agent, metadata, timestamp
                    ) VALUES (
                        :user_id, :action, :resource_type, :resource_id,
                        :ip_address, :user_agent, :metadata, NOW()
                    )
                """)
                
                await self.db_session.execute(query, {
                    'user_id': user_id,
                    'action': action,
                    'resource_type': resource_type,
                    'resource_id': resource_id,
                    'ip_address': ip_address,
                    'user_agent': user_agent,
                    'metadata': json.dumps(metadata) if metadata else None
                })
                await self.db_session.commit()
            
            # Also log to application logger
            logger.info(
                f"Audit: user={user_id}, action={action}, "
                f"resource={resource_type}:{resource_id or 'N/A'}, "
                f"ip={ip_address or 'N/A'}"
            )
        except Exception as e:
            logger.error(f"Error logging audit action: {e}")
    
    async def log_admin_action(
        self,
        admin_user_id: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Log an admin action (with higher priority)"""
        metadata = metadata or {}
        metadata['admin_action'] = True
        await self.log_action(
            admin_user_id, action, resource_type, resource_id,
            ip_address, user_agent, metadata
        )
    
    async def log_user_action(
        self,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Log a regular user action"""
        await self.log_action(
            user_id, action, resource_type, resource_id,
            ip_address, user_agent, metadata
        )
    
    async def log_security_event(
        self,
        event_type: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Log a security-related event
        
        Args:
            event_type: Type of security event (failed_login, suspicious_activity, etc.)
            user_id: User ID if applicable
            ip_address: IP address
            details: Additional details
        """
        await self.log_action(
            user_id or 'system',
            f'security_{event_type}',
            'security',
            None,
            ip_address,
            None,
            details
        )

