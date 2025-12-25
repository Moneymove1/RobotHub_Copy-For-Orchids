"""
Support Endpoints
Tickets, Live Chat, FAQ
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.support_ticket import SupportTicket, TicketMessage
from app.models.faq import FAQ
from app.services.notification_service import notification_service

router = APIRouter()


# Schemas
class CreateTicketRequest(BaseModel):
    subject: str
    category: str
    priority: str = "medium"
    message: str


class TicketMessageRequest(BaseModel):
    message: str


class TicketResponse(BaseModel):
    id: str
    ticketNumber: str
    subject: str
    category: str
    priority: str
    status: str
    createdAt: datetime
    updatedAt: datetime


class TicketDetailResponse(TicketResponse):
    messages: List["MessageResponse"]


class MessageResponse(BaseModel):
    id: str
    message: str
    senderType: str  # user, support
    senderName: str
    createdAt: datetime


class FAQResponse(BaseModel):
    id: str
    category: str
    question: str
    answer: str


# Endpoints
@router.get("/tickets", response_model=List[TicketResponse])
async def get_tickets(
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's support tickets"""
    tickets = await SupportTicket.get_by_user(db, current_user.id, status=status)
    
    return [
        TicketResponse(
            id=str(t.id),
            ticketNumber=t.ticket_number,
            subject=t.subject,
            category=t.category,
            priority=t.priority,
            status=t.status,
            createdAt=t.created_at,
            updatedAt=t.updated_at,
        )
        for t in tickets
    ]


@router.post("/tickets", response_model=TicketResponse)
async def create_ticket(
    request: CreateTicketRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create support ticket"""
    ticket = SupportTicket(
        user_id=current_user.id,
        subject=request.subject,
        category=request.category,
        priority=request.priority,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    
    # Add initial message
    message = TicketMessage(
        ticket_id=ticket.id,
        user_id=current_user.id,
        message=request.message,
        sender_type="user",
    )
    db.add(message)
    await db.commit()
    
    # Notify support team
    await notification_service.notify_support_new_ticket(ticket)
    
    return TicketResponse(
        id=str(ticket.id),
        ticketNumber=ticket.ticket_number,
        subject=ticket.subject,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        createdAt=ticket.created_at,
        updatedAt=ticket.updated_at,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get ticket details"""
    ticket = await SupportTicket.get_by_id(db, ticket_id)
    
    if not ticket or ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    messages = await TicketMessage.get_by_ticket(db, ticket.id)
    
    return TicketDetailResponse(
        id=str(ticket.id),
        ticketNumber=ticket.ticket_number,
        subject=ticket.subject,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        createdAt=ticket.created_at,
        updatedAt=ticket.updated_at,
        messages=[
            MessageResponse(
                id=str(m.id),
                message=m.message,
                senderType=m.sender_type,
                senderName=m.user.first_name if m.user else "Support",
                createdAt=m.created_at,
            )
            for m in messages
        ]
    )


@router.post("/tickets/{ticket_id}/messages", response_model=MessageResponse)
async def add_ticket_message(
    ticket_id: str,
    request: TicketMessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add message to ticket"""
    ticket = await SupportTicket.get_by_id(db, ticket_id)
    
    if not ticket or ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    if ticket.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot add message to closed ticket"
        )
    
    message = TicketMessage(
        ticket_id=ticket.id,
        user_id=current_user.id,
        message=request.message,
        sender_type="user",
    )
    db.add(message)
    
    # Reopen if waiting for user
    if ticket.status == "waiting_for_user":
        ticket.status = "open"
    
    ticket.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(message)
    
    return MessageResponse(
        id=str(message.id),
        message=message.message,
        senderType=message.sender_type,
        senderName=current_user.first_name,
        createdAt=message.created_at,
    )


@router.post("/tickets/{ticket_id}/close")
async def close_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Close ticket"""
    ticket = await SupportTicket.get_by_id(db, ticket_id)
    
    if not ticket or ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    ticket.status = "closed"
    ticket.closed_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "Ticket closed"}


@router.get("/faq", response_model=List[FAQResponse])
async def get_faq(
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get FAQ entries"""
    faqs = await FAQ.get_all(db, category=category)
    
    return [
        FAQResponse(
            id=str(f.id),
            category=f.category,
            question=f.question,
            answer=f.answer,
        )
        for f in faqs
    ]

