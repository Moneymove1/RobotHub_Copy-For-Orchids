"""
Audit Service
Security and activity logging
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)


class AuditService:
    """Service for audit logging"""
    
    async def log(
        self,
        db: AsyncSession,
        action: str,
        user_id: Optional[uuid.UUID] = None,
        category: str = "general",
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """Create audit log entry"""
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            category=category,
            ip_address=ip,
            user_agent=user_agent,
            metadata=metadata or {},
        )
        db.add(audit_log)
        await db.commit()
        await db.refresh(audit_log)
        
        logger.info(f"Audit: {category}.{action} by user {user_id}")
        return audit_log
    
    async def log_login_attempt(
        self,
        db: AsyncSession,
        email: str,
        success: bool,
        ip: str,
        user_agent: str = None,
        reason: str = None
    ):
        """Log login attempt"""
        action = "login_success" if success else "login_failed"
        await self.log(
            db,
            action=action,
            category="auth",
            ip=ip,
            user_agent=user_agent,
            metadata={"email": email, "reason": reason} if not success else {"email": email}
        )
    
    async def log_admin_action(
        self,
        db: AsyncSession,
        admin_id: uuid.UUID,
        action: str,
        target_type: str,
        target_id: str,
        changes: Dict[str, Any] = None
    ):
        """Log admin action"""
        await self.log(
            db,
            action=action,
            user_id=admin_id,
            category="admin",
            metadata={
                "target_type": target_type,
                "target_id": target_id,
                "changes": changes
            }
        )
    
    async def log_security_event(
        self,
        db: AsyncSession,
        event_type: str,
        user_id: Optional[uuid.UUID] = None,
        ip: str = None,
        details: Dict[str, Any] = None
    ):
        """Log security event"""
        await self.log(
            db,
            action=event_type,
            user_id=user_id,
            category="security",
            ip=ip,
            metadata=details
        )


audit_service = AuditService()

