"""
Support Service
API for ticket management and messaging
"""
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import asyncpg
import os
import logging

from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Support Service",
    description="API for support tickets and messaging",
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


@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://robothub:robothub@localhost:5432/robothub"),
        min_size=5,
        max_size=20
    )
    logger.info("Support service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


# Request/Response Models
class CreateTicketRequest(BaseModel):
    subject: str
    category: Optional[str] = 'general'
    priority: Optional[str] = 'normal'
    message: str


class SendMessageRequest(BaseModel):
    body: str
    is_internal: Optional[bool] = False


class UpdateTicketRequest(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[str] = None


class TicketResponse(BaseModel):
    id: str
    user_id: str
    user_email: Optional[str]
    subject: str
    category: Optional[str]
    status: str
    priority: str
    assigned_to: Optional[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]
    message_count: int


# User Endpoints
@app.get("/api/support/tickets")
async def get_my_tickets(
    status: Optional[str] = None,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user)
):
    """Get user's tickets"""
    user_id = current_user['id']
    
    query = """
        SELECT 
            t.*,
            (SELECT COUNT(*) FROM ticket_messages WHERE ticket_id = t.id) as message_count
        FROM tickets t
        WHERE t.user_id = $1
    """
    params = [user_id]
    
    if status:
        params.append(status)
        query += f" AND t.status = ${len(params)}"
    
    query += " ORDER BY t.updated_at DESC"
    query += f" LIMIT ${len(params) + 1} OFFSET ${len(params) + 2}"
    params.extend([limit, offset])
    
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        return [dict(row) for row in rows]


@app.post("/api/support/tickets")
async def create_ticket(
    request: CreateTicketRequest,
    current_user: dict = Depends(get_current_user)
):
    """Create a new support ticket"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            # Create ticket
            ticket = await conn.fetchrow("""
                INSERT INTO tickets (user_id, subject, category, priority, status)
                VALUES ($1, $2, $3, $4, 'open')
                RETURNING id, created_at
            """, user_id, request.subject, request.category, request.priority)
            
            # Add initial message
            await conn.execute("""
                INSERT INTO ticket_messages (ticket_id, author_user_id, body)
                VALUES ($1, $2, $3)
            """, ticket['id'], user_id, request.message)
            
            # Audit log
            await conn.execute("""
                INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
                VALUES ($1, 'TICKET_CREATE', 'ticket', $2, $3)
            """, user_id, ticket['id'], {'subject': request.subject})
            
            logger.info(f"Ticket created: {ticket['id']} by user {user_id}")
            
            return {
                'id': str(ticket['id']),
                'created_at': ticket['created_at'],
                'message': 'Ticket created successfully'
            }


@app.get("/api/support/tickets/{ticket_id}")
async def get_ticket(
    ticket_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get ticket details"""
    user_id = current_user['id']
    is_admin = current_user.get('role') in ('admin', 'super_admin')
    
    async with db_pool.acquire() as conn:
        ticket = await conn.fetchrow("""
            SELECT t.*, u.email as user_email
            FROM tickets t
            JOIN users u ON u.id = t.user_id
            WHERE t.id = $1
        """, ticket_id)
        
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        # Check ownership (unless admin)
        if ticket['user_id'] != user_id and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        return dict(ticket)


@app.get("/api/support/tickets/{ticket_id}/messages")
async def get_ticket_messages(
    ticket_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get messages for a ticket"""
    user_id = current_user['id']
    is_admin = current_user.get('role') in ('admin', 'super_admin')
    
    async with db_pool.acquire() as conn:
        # Check ownership
        ticket = await conn.fetchrow(
            "SELECT user_id FROM tickets WHERE id = $1",
            ticket_id
        )
        
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        if ticket['user_id'] != user_id and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        # Get messages (exclude internal if not admin)
        query = """
            SELECT 
                m.*,
                u.email as author_email,
                COALESCE(up.full_name, split_part(u.email, '@', 1)) as author_name
            FROM ticket_messages m
            LEFT JOIN users u ON u.id = m.author_user_id
            LEFT JOIN user_profile up ON up.user_id = m.author_user_id
            WHERE m.ticket_id = $1
        """
        
        if not is_admin:
            query += " AND NOT m.is_internal"
        
        query += " ORDER BY m.created_at ASC"
        
        rows = await conn.fetch(query, ticket_id)
        
        return [{
            'id': str(row['id']),
            'ticket_id': str(row['ticket_id']),
            'author_id': str(row['author_user_id']) if row['author_user_id'] else None,
            'author_name': row['author_name'] or 'System',
            'author_email': row['author_email'],
            'body': row['body'],
            'is_internal': row['is_internal'],
            'attachments': row['attachments'],
            'created_at': row['created_at'],
        } for row in rows]


@app.post("/api/support/tickets/{ticket_id}/messages")
async def send_message(
    ticket_id: str,
    request: SendMessageRequest,
    current_user: dict = Depends(get_current_user)
):
    """Send a message to a ticket"""
    user_id = current_user['id']
    is_admin = current_user.get('role') in ('admin', 'super_admin')
    
    async with db_pool.acquire() as conn:
        ticket = await conn.fetchrow(
            "SELECT user_id, status FROM tickets WHERE id = $1",
            ticket_id
        )
        
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        if ticket['user_id'] != user_id and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        # Only admins can send internal messages
        is_internal = request.is_internal if is_admin else False
        
        # Create message
        msg = await conn.fetchrow("""
            INSERT INTO ticket_messages (ticket_id, author_user_id, body, is_internal)
            VALUES ($1, $2, $3, $4)
            RETURNING id, created_at
        """, ticket_id, user_id, request.body, is_internal)
        
        # Update ticket timestamp and status
        new_status = 'pending' if is_admin else 'open'
        await conn.execute("""
            UPDATE tickets 
            SET updated_at = NOW(), status = $1
            WHERE id = $2
        """, new_status, ticket_id)
        
        return {
            'id': str(msg['id']),
            'created_at': msg['created_at'],
            'message': 'Message sent'
        }


@app.post("/api/support/tickets/{ticket_id}/close")
async def close_ticket(
    ticket_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Close a ticket"""
    user_id = current_user['id']
    is_admin = current_user.get('role') in ('admin', 'super_admin')
    
    async with db_pool.acquire() as conn:
        ticket = await conn.fetchrow(
            "SELECT user_id FROM tickets WHERE id = $1",
            ticket_id
        )
        
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        if ticket['user_id'] != user_id and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        await conn.execute("""
            UPDATE tickets 
            SET status = 'closed', closed_at = NOW(), updated_at = NOW()
            WHERE id = $1
        """, ticket_id)
        
        return {'message': 'Ticket closed'}


# Admin Endpoints
@app.get("/api/admin/support/tickets")
async def admin_get_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[str] = None,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(require_admin)
):
    """Admin: Get all tickets with filters"""
    query = """
        SELECT 
            t.*,
            u.email as user_email,
            (SELECT COUNT(*) FROM ticket_messages WHERE ticket_id = t.id) as message_count
        FROM tickets t
        JOIN users u ON u.id = t.user_id
        WHERE 1=1
    """
    params = []
    
    if status:
        params.append(status)
        query += f" AND t.status = ${len(params)}"
    
    if priority:
        params.append(priority)
        query += f" AND t.priority = ${len(params)}"
    
    if assigned_to:
        params.append(assigned_to)
        query += f" AND t.assigned_to = ${len(params)}"
    
    query += " ORDER BY t.priority DESC, t.updated_at DESC"
    query += f" LIMIT ${len(params) + 1} OFFSET ${len(params) + 2}"
    params.extend([limit, offset])
    
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        
        # Get counts
        counts = await conn.fetchrow("""
            SELECT 
                COUNT(*) FILTER (WHERE status = 'open') as open_count,
                COUNT(*) FILTER (WHERE status = 'pending') as pending_count,
                COUNT(*) FILTER (WHERE status = 'resolved') as resolved_count,
                COUNT(*) as total_count
            FROM tickets
        """)
        
        return {
            'tickets': [dict(row) for row in rows],
            'counts': dict(counts),
        }


@app.put("/api/admin/support/tickets/{ticket_id}")
async def admin_update_ticket(
    ticket_id: str,
    request: UpdateTicketRequest,
    current_user: dict = Depends(require_admin)
):
    """Admin: Update ticket"""
    updates = []
    params = []
    
    if request.status:
        params.append(request.status)
        updates.append(f"status = ${len(params)}")
        if request.status == 'resolved':
            updates.append("resolved_at = NOW()")
    
    if request.priority:
        params.append(request.priority)
        updates.append(f"priority = ${len(params)}")
    
    if request.assigned_to:
        params.append(request.assigned_to)
        updates.append(f"assigned_to = ${len(params)}")
    
    if not updates:
        return {'message': 'No updates provided'}
    
    params.append(ticket_id)
    query = f"""
        UPDATE tickets 
        SET {', '.join(updates)}, updated_at = NOW()
        WHERE id = ${len(params)}
        RETURNING id, status, priority, assigned_to
    """
    
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow(query, *params)
        
        if not result:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        return dict(result)


@app.post("/api/admin/support/tickets/{ticket_id}/assign")
async def admin_assign_ticket(
    ticket_id: str,
    assignee_id: str,
    current_user: dict = Depends(require_admin)
):
    """Admin: Assign ticket to admin user"""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE tickets 
            SET assigned_to = $1, updated_at = NOW()
            WHERE id = $2
        """, assignee_id, ticket_id)
        
        return {'message': 'Ticket assigned'}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "support"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8009)

