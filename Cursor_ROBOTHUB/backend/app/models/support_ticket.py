"""
Support Ticket Models
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional
import uuid

from app.core.database import Base


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    ticket_number = Column(String(20), unique=True, nullable=False)
    
    subject = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False)  # general, billing, technical, trading
    priority = Column(String(20), default="medium")  # low, medium, high, urgent
    status = Column(String(50), default="open")  # open, in_progress, waiting_for_user, closed
    
    assigned_to_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    closed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.ticket_number:
            self.ticket_number = f"TK{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, ticket_id: str) -> Optional["SupportTicket"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(ticket_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        status: Optional[str] = None
    ) -> List["SupportTicket"]:
        query = select(cls).where(cls.user_id == user_id)
        if status:
            query = query.where(cls.status == status)
        query = query.order_by(cls.updated_at.desc())
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def get_all(
        cls,
        db: AsyncSession,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        limit: int = 50
    ) -> List["SupportTicket"]:
        query = select(cls)
        if status:
            query = query.where(cls.status == status)
        if priority:
            query = query.where(cls.priority == priority)
        query = query.order_by(cls.updated_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def count(cls, db: AsyncSession, status: Optional[str] = None) -> int:
        query = select(func.count(cls.id))
        if status:
            query = query.where(cls.status == status)
        result = await db.execute(query)
        return result.scalar() or 0


class TicketMessage(Base):
    __tablename__ = "ticket_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("support_tickets.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    message = Column(Text, nullable=False)
    sender_type = Column(String(20), nullable=False)  # user, support
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    user = relationship("User")
    
    @classmethod
    async def get_by_ticket(cls, db: AsyncSession, ticket_id: uuid.UUID) -> List["TicketMessage"]:
        result = await db.execute(
            select(cls).where(cls.ticket_id == ticket_id).order_by(cls.created_at.asc())
        )
        return result.scalars().all()

