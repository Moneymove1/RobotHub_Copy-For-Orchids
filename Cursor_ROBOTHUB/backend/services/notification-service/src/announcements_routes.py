"""
Announcements Routes
System-wide announcements and banners
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from backend.shared.middleware import get_current_user, require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# ROUTERS
# ============================================================================

router = APIRouter(prefix="/api/announcements", tags=["announcements"])
admin_router = APIRouter(prefix="/api/admin/announcements", tags=["admin-announcements"])

# Database pool
db_pool = None


def set_db_pool(pool):
    global db_pool
    db_pool = pool


# ============================================================================
# MODELS
# ============================================================================

class CreateAnnouncementRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    level: str = Field(default="info", pattern="^(info|warning|critical|success)$")
    target_roles: Optional[List[str]] = None
    target_scopes: Optional[List[str]] = None
    is_dismissible: bool = True
    show_on_pages: Optional[List[str]] = None
    cta_text: Optional[str] = None
    cta_url: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    priority: int = Field(default=0, ge=0, le=100)


class UpdateAnnouncementRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    body: Optional[str] = Field(None, min_length=1)
    level: Optional[str] = Field(None, pattern="^(info|warning|critical|success)$")
    target_roles: Optional[List[str]] = None
    target_scopes: Optional[List[str]] = None
    is_dismissible: Optional[bool] = None
    show_on_pages: Optional[List[str]] = None
    cta_text: Optional[str] = None
    cta_url: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    priority: Optional[int] = Field(None, ge=0, le=100)
    is_published: Optional[bool] = None


class AnnouncementResponse(BaseModel):
    id: str
    title: str
    body: str
    level: str
    target_roles: List[str]
    target_scopes: List[str]
    is_dismissible: bool
    show_on_pages: List[str]
    cta_text: Optional[str]
    cta_url: Optional[str]
    is_published: bool
    starts_at: Optional[datetime]
    ends_at: Optional[datetime]
    priority: int
    created_at: datetime
    updated_at: datetime


class AnnouncementListResponse(BaseModel):
    items: List[AnnouncementResponse]
    total: int


# ============================================================================
# PUBLIC/MEMBER ROUTES
# ============================================================================

@router.get("/active", response_model=List[AnnouncementResponse])
async def get_active_announcements(
    page: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get active announcements for the current user."""
    user_id = current_user['id']
    user_role = current_user.get('role', 'member')
    
    async with db_pool.acquire() as conn:
        # Get user's scopes
        scopes = await conn.fetch("""
            SELECT scope FROM entitlements
            WHERE user_id = $1 AND is_active = TRUE
              AND (ends_at IS NULL OR ends_at > NOW())
        """, user_id)
        user_scopes = [row['scope'] for row in scopes]
        
        # Get announcements
        rows = await conn.fetch("""
            SELECT a.*
            FROM announcements a
            LEFT JOIN announcement_dismissals d 
                ON d.announcement_id = a.id AND d.user_id = $1
            WHERE 
                a.is_published = TRUE
                AND d.id IS NULL
                AND (a.starts_at IS NULL OR a.starts_at <= NOW())
                AND (a.ends_at IS NULL OR a.ends_at > NOW())
                AND (
                    a.target_roles = '{}'
                    OR $2 = ANY(a.target_roles)
                )
                AND (
                    a.target_scopes = '{}'
                    OR a.target_scopes && $3::text[]
                )
            ORDER BY a.priority DESC, a.created_at DESC
            LIMIT 10
        """, user_id, user_role, user_scopes)
        
        announcements = []
        for row in rows:
            # Filter by page if specified
            if page and row['show_on_pages'] and len(row['show_on_pages']) > 0:
                if page not in row['show_on_pages']:
                    continue
            
            announcements.append(AnnouncementResponse(
                id=str(row['id']),
                title=row['title'],
                body=row['body'],
                level=row['level'],
                target_roles=row['target_roles'] or [],
                target_scopes=row['target_scopes'] or [],
                is_dismissible=row['is_dismissible'],
                show_on_pages=row['show_on_pages'] or [],
                cta_text=row['cta_text'],
                cta_url=row['cta_url'],
                is_published=row['is_published'],
                starts_at=row['starts_at'],
                ends_at=row['ends_at'],
                priority=row['priority'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
            ))
        
        return announcements


@router.post("/{announcement_id}/dismiss")
async def dismiss_announcement(
    announcement_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Dismiss an announcement for the current user."""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Check announcement exists and is dismissible
        ann = await conn.fetchrow("""
            SELECT id, is_dismissible FROM announcements WHERE id = $1
        """, announcement_id)
        
        if not ann:
            raise HTTPException(status_code=404, detail="Announcement not found")
        
        if not ann['is_dismissible']:
            raise HTTPException(status_code=400, detail="This announcement cannot be dismissed")
        
        # Record dismissal
        await conn.execute("""
            INSERT INTO announcement_dismissals (announcement_id, user_id)
            VALUES ($1, $2)
            ON CONFLICT (announcement_id, user_id) DO NOTHING
        """, announcement_id, user_id)
        
        return {"ok": True, "message": "Announcement dismissed"}


# ============================================================================
# ADMIN ROUTES
# ============================================================================

@admin_router.get("", response_model=AnnouncementListResponse)
async def admin_list_announcements(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_published: Optional[bool] = None,
    level: Optional[str] = None,
    current_user: dict = Depends(require_admin)
):
    """Admin: List all announcements."""
    offset = (page - 1) * page_size
    
    async with db_pool.acquire() as conn:
        where_clauses = ["1=1"]
        params = []
        param_idx = 1
        
        if is_published is not None:
            where_clauses.append(f"is_published = ${param_idx}")
            params.append(is_published)
            param_idx += 1
        
        if level:
            where_clauses.append(f"level = ${param_idx}")
            params.append(level)
            param_idx += 1
        
        where_sql = " AND ".join(where_clauses)
        
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM announcements WHERE {where_sql}",
            *params
        )
        
        params.extend([page_size, offset])
        rows = await conn.fetch(f"""
            SELECT *
            FROM announcements
            WHERE {where_sql}
            ORDER BY created_at DESC
            LIMIT ${param_idx} OFFSET ${param_idx + 1}
        """, *params)
        
        items = [
            AnnouncementResponse(
                id=str(row['id']),
                title=row['title'],
                body=row['body'],
                level=row['level'],
                target_roles=row['target_roles'] or [],
                target_scopes=row['target_scopes'] or [],
                is_dismissible=row['is_dismissible'],
                show_on_pages=row['show_on_pages'] or [],
                cta_text=row['cta_text'],
                cta_url=row['cta_url'],
                is_published=row['is_published'],
                starts_at=row['starts_at'],
                ends_at=row['ends_at'],
                priority=row['priority'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
            )
            for row in rows
        ]
        
        return AnnouncementListResponse(items=items, total=total)


@admin_router.post("", response_model=AnnouncementResponse, status_code=201)
async def admin_create_announcement(
    request: CreateAnnouncementRequest,
    current_user: dict = Depends(require_admin)
):
    """Admin: Create a new announcement."""
    admin_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO announcements (
                title, body, level, target_roles, target_scopes,
                is_dismissible, show_on_pages, cta_text, cta_url,
                starts_at, ends_at, priority, is_published, created_by
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, FALSE, $13)
            RETURNING *
        """,
            request.title, request.body, request.level,
            request.target_roles or [], request.target_scopes or [],
            request.is_dismissible, request.show_on_pages or [],
            request.cta_text, request.cta_url,
            request.starts_at, request.ends_at, request.priority,
            admin_id
        )
        
        logger.info(f"Announcement created by admin {admin_id}: {row['title']}")
        
        return AnnouncementResponse(
            id=str(row['id']),
            title=row['title'],
            body=row['body'],
            level=row['level'],
            target_roles=row['target_roles'] or [],
            target_scopes=row['target_scopes'] or [],
            is_dismissible=row['is_dismissible'],
            show_on_pages=row['show_on_pages'] or [],
            cta_text=row['cta_text'],
            cta_url=row['cta_url'],
            is_published=row['is_published'],
            starts_at=row['starts_at'],
            ends_at=row['ends_at'],
            priority=row['priority'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
        )


@admin_router.put("/{announcement_id}", response_model=AnnouncementResponse)
async def admin_update_announcement(
    announcement_id: str,
    request: UpdateAnnouncementRequest,
    current_user: dict = Depends(require_admin)
):
    """Admin: Update an announcement."""
    async with db_pool.acquire() as conn:
        existing = await conn.fetchval(
            "SELECT id FROM announcements WHERE id = $1",
            announcement_id
        )
        if not existing:
            raise HTTPException(status_code=404, detail="Announcement not found")
        
        # Build update
        updates = []
        params = []
        param_idx = 1
        
        for field in [
            'title', 'body', 'level', 'target_roles', 'target_scopes',
            'is_dismissible', 'show_on_pages', 'cta_text', 'cta_url',
            'starts_at', 'ends_at', 'priority', 'is_published'
        ]:
            value = getattr(request, field, None)
            if value is not None:
                updates.append(f"{field} = ${param_idx}")
                params.append(value)
                param_idx += 1
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        updates.append("updated_at = NOW()")
        params.append(announcement_id)
        
        update_sql = f"""
            UPDATE announcements
            SET {', '.join(updates)}
            WHERE id = ${param_idx}
            RETURNING *
        """
        row = await conn.fetchrow(update_sql, *params)
        
        logger.info(f"Announcement updated: {announcement_id}")
        
        return AnnouncementResponse(
            id=str(row['id']),
            title=row['title'],
            body=row['body'],
            level=row['level'],
            target_roles=row['target_roles'] or [],
            target_scopes=row['target_scopes'] or [],
            is_dismissible=row['is_dismissible'],
            show_on_pages=row['show_on_pages'] or [],
            cta_text=row['cta_text'],
            cta_url=row['cta_url'],
            is_published=row['is_published'],
            starts_at=row['starts_at'],
            ends_at=row['ends_at'],
            priority=row['priority'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
        )


@admin_router.post("/{announcement_id}/publish")
async def admin_publish_announcement(
    announcement_id: str,
    current_user: dict = Depends(require_admin)
):
    """Admin: Publish an announcement."""
    async with db_pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE announcements
            SET is_published = TRUE, updated_at = NOW()
            WHERE id = $1 AND is_published = FALSE
        """, announcement_id)
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Announcement not found or already published")
        
        logger.info(f"Announcement published: {announcement_id}")
        
        return {"ok": True, "message": "Announcement published"}


@admin_router.post("/{announcement_id}/unpublish")
async def admin_unpublish_announcement(
    announcement_id: str,
    current_user: dict = Depends(require_admin)
):
    """Admin: Unpublish an announcement."""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            UPDATE announcements
            SET is_published = FALSE, updated_at = NOW()
            WHERE id = $1
        """, announcement_id)
        
        logger.info(f"Announcement unpublished: {announcement_id}")
        
        return {"ok": True, "message": "Announcement unpublished"}


@admin_router.delete("/{announcement_id}")
async def admin_delete_announcement(
    announcement_id: str,
    current_user: dict = Depends(require_admin)
):
    """Admin: Delete an announcement."""
    async with db_pool.acquire() as conn:
        result = await conn.execute("""
            DELETE FROM announcements WHERE id = $1
        """, announcement_id)
        
        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="Announcement not found")
        
        logger.info(f"Announcement deleted: {announcement_id}")
        
        return {"ok": True, "message": "Announcement deleted"}

