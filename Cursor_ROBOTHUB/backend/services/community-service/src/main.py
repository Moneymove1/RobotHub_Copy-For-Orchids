"""
Community Service
API for community features: posts, comments, reactions, groups
"""
from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import asyncpg
import os
import logging
import uuid

from backend.shared.middleware import get_current_user
from backend.shared.entitlements_service import (
    EntitlementsService, EntitlementScope
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Community Service",
    description="API for community features",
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
    logger.info("Community service started")


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


def get_entitlements_service():
    return EntitlementsService(db_pool)


# Request/Response Models
class CreatePostRequest(BaseModel):
    group_code: str
    content: str
    media: Optional[List[dict]] = []
    tags: Optional[List[str]] = []


class CreateCommentRequest(BaseModel):
    content: str
    parent_comment_id: Optional[str] = None


class PostResponse(BaseModel):
    id: str
    group_id: str
    group_code: str
    author_id: str
    author_name: str
    author_avatar: Optional[str]
    content: str
    media: List[dict]
    tags: List[str]
    is_pinned: bool
    likes_count: int
    comments_count: int
    user_liked: bool
    created_at: datetime
    updated_at: datetime


class CommentResponse(BaseModel):
    id: str
    post_id: str
    author_id: str
    author_name: str
    author_avatar: Optional[str]
    content: str
    created_at: datetime


class GroupResponse(BaseModel):
    id: str
    code: str
    name: str
    description: Optional[str]
    visibility: str
    required_scope: Optional[str]
    member_count: int
    post_count: int
    user_has_access: bool


# Scope mapping
SCOPE_MAPPING = {
    'signals': EntitlementScope.SIGNALS,
    'robot': EntitlementScope.ROBOT,
    'vip': EntitlementScope.VIP,
    'community': EntitlementScope.COMMUNITY,
}


async def check_group_access(user_id: str, group_code: str, entitlements: EntitlementsService) -> bool:
    """Check if user has access to a community group"""
    async with db_pool.acquire() as conn:
        group = await conn.fetchrow("""
            SELECT required_scope, visibility FROM community_groups WHERE code = $1
        """, group_code)
        
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Public groups are accessible to all authenticated users
        if group['visibility'] == 'public':
            return True
        
        # Check required scope
        required_scope = group['required_scope']
        if required_scope:
            scope = SCOPE_MAPPING.get(required_scope)
            if scope:
                # VIP has access to all groups
                has_vip = await entitlements.user_has_scope(user_id, EntitlementScope.VIP)
                if has_vip:
                    return True
                
                return await entitlements.user_has_scope(user_id, scope)
        
        return True


# Endpoints
@app.get("/api/community/groups")
async def get_groups(
    current_user: dict = Depends(get_current_user),
    entitlements: EntitlementsService = Depends(get_entitlements_service)
):
    """Get all community groups with access status"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        groups = await conn.fetch("""
            SELECT 
                g.*,
                (SELECT COUNT(*) FROM community_posts WHERE group_id = g.id AND NOT is_deleted) as post_count
            FROM community_groups g
            ORDER BY 
                CASE g.code 
                    WHEN 'GENERAL' THEN 1
                    WHEN 'SIGNALS' THEN 2
                    WHEN 'ROBOT' THEN 3
                    WHEN 'VIP' THEN 4
                    ELSE 5
                END
        """)
        
        result = []
        for g in groups:
            has_access = await check_group_access(user_id, g['code'], entitlements)
            result.append({
                'id': str(g['id']),
                'code': g['code'],
                'name': g['name'],
                'description': g['description'],
                'visibility': g['visibility'],
                'required_scope': g['required_scope'],
                'post_count': g['post_count'],
                'member_count': 0,  # Could be calculated
                'user_has_access': has_access,
            })
        
        return result


@app.get("/api/community/posts")
async def get_posts(
    group: Optional[str] = None,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    entitlements: EntitlementsService = Depends(get_entitlements_service)
):
    """Get community posts with optional group filter"""
    user_id = current_user['id']
    
    # Build query
    query = """
        SELECT 
            p.*,
            g.code as group_code,
            u.email as author_email,
            COALESCE(up.full_name, split_part(u.email, '@', 1)) as author_name,
            up.avatar_url as author_avatar,
            EXISTS(
                SELECT 1 FROM reactions 
                WHERE target_type = 'post' AND target_id = p.id AND user_id = $1
            ) as user_liked
        FROM community_posts p
        JOIN community_groups g ON g.id = p.group_id
        JOIN users u ON u.id = p.author_user_id
        LEFT JOIN user_profile up ON up.user_id = u.id
        WHERE NOT p.is_deleted
    """
    params = [user_id]
    
    if group:
        # Check access to group
        has_access = await check_group_access(user_id, group, entitlements)
        if not has_access:
            raise HTTPException(status_code=403, detail="No access to this group")
        
        params.append(group)
        query += f" AND g.code = ${len(params)}"
    
    query += " ORDER BY p.is_pinned DESC, p.created_at DESC"
    query += f" LIMIT ${len(params) + 1} OFFSET ${len(params) + 2}"
    params.extend([limit, offset])
    
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(query, *params)
        
        posts = []
        for row in rows:
            # Check if user can access this group
            has_access = await check_group_access(user_id, row['group_code'], entitlements)
            
            posts.append({
                'id': str(row['id']),
                'group_id': str(row['group_id']),
                'group_code': row['group_code'],
                'author_id': str(row['author_user_id']),
                'author_name': row['author_name'],
                'author_avatar': row['author_avatar'],
                'content': row['content'] if has_access else '[Content restricted]',
                'media': row['media_json'] if has_access else [],
                'tags': row['tags'] or [],
                'is_pinned': row['is_pinned'],
                'likes_count': row['likes_count'],
                'comments_count': row['comments_count'],
                'user_liked': row['user_liked'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at'],
                'has_access': has_access,
            })
        
        return posts


@app.post("/api/community/posts")
async def create_post(
    request: CreatePostRequest,
    current_user: dict = Depends(get_current_user),
    entitlements: EntitlementsService = Depends(get_entitlements_service)
):
    """Create a new community post"""
    user_id = current_user['id']
    
    # Check group access
    has_access = await check_group_access(user_id, request.group_code, entitlements)
    if not has_access:
        raise HTTPException(status_code=403, detail="No access to post in this group")
    
    async with db_pool.acquire() as conn:
        # Get group ID
        group = await conn.fetchrow(
            "SELECT id FROM community_groups WHERE code = $1",
            request.group_code
        )
        if not group:
            raise HTTPException(status_code=404, detail="Group not found")
        
        # Create post
        post = await conn.fetchrow("""
            INSERT INTO community_posts (
                group_id, author_user_id, content, media_json, tags
            ) VALUES ($1, $2, $3, $4, $5)
            RETURNING id, created_at
        """, group['id'], user_id, request.content, request.media, request.tags)
        
        # Audit log
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'COMMUNITY_POST_CREATE', 'community_post', $2, $3)
        """, user_id, post['id'], {'group': request.group_code})
        
        logger.info(f"User {user_id} created post in {request.group_code}")
        
        return {
            'id': str(post['id']),
            'created_at': post['created_at'],
            'message': 'Post created successfully'
        }


@app.post("/api/community/posts/{post_id}/like")
async def toggle_like(
    post_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Toggle like on a post"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Check if already liked
        existing = await conn.fetchrow("""
            SELECT id FROM reactions
            WHERE target_type = 'post' AND target_id = $1 AND user_id = $2
        """, post_id, user_id)
        
        if existing:
            # Unlike
            await conn.execute("""
                DELETE FROM reactions WHERE id = $1
            """, existing['id'])
            
            await conn.execute("""
                UPDATE community_posts 
                SET likes_count = GREATEST(0, likes_count - 1)
                WHERE id = $1
            """, post_id)
            
            return {'liked': False, 'message': 'Like removed'}
        else:
            # Like
            await conn.execute("""
                INSERT INTO reactions (target_type, target_id, user_id, type)
                VALUES ('post', $1, $2, 'like')
            """, post_id, user_id)
            
            await conn.execute("""
                UPDATE community_posts 
                SET likes_count = likes_count + 1
                WHERE id = $1
            """, post_id)
            
            return {'liked': True, 'message': 'Post liked'}


@app.get("/api/community/posts/{post_id}/comments")
async def get_comments(
    post_id: str,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user)
):
    """Get comments for a post"""
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                c.*,
                u.email as author_email,
                COALESCE(up.full_name, split_part(u.email, '@', 1)) as author_name,
                up.avatar_url as author_avatar
            FROM community_comments c
            JOIN users u ON u.id = c.author_user_id
            LEFT JOIN user_profile up ON up.user_id = u.id
            WHERE c.post_id = $1 AND NOT c.is_deleted
            ORDER BY c.created_at ASC
            LIMIT $2 OFFSET $3
        """, post_id, limit, offset)
        
        return [{
            'id': str(row['id']),
            'post_id': str(row['post_id']),
            'parent_comment_id': str(row['parent_comment_id']) if row['parent_comment_id'] else None,
            'author_id': str(row['author_user_id']),
            'author_name': row['author_name'],
            'author_avatar': row['author_avatar'],
            'content': row['content'],
            'created_at': row['created_at'],
        } for row in rows]


@app.post("/api/community/posts/{post_id}/comments")
async def create_comment(
    post_id: str,
    request: CreateCommentRequest,
    current_user: dict = Depends(get_current_user)
):
    """Create a comment on a post"""
    user_id = current_user['id']
    
    async with db_pool.acquire() as conn:
        # Verify post exists
        post = await conn.fetchrow(
            "SELECT id FROM community_posts WHERE id = $1 AND NOT is_deleted",
            post_id
        )
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        
        # Create comment
        comment = await conn.fetchrow("""
            INSERT INTO community_comments (
                post_id, author_user_id, parent_comment_id, content
            ) VALUES ($1, $2, $3, $4)
            RETURNING id, created_at
        """, post_id, user_id, request.parent_comment_id, request.content)
        
        # Update comment count
        await conn.execute("""
            UPDATE community_posts 
            SET comments_count = comments_count + 1
            WHERE id = $1
        """, post_id)
        
        return {
            'id': str(comment['id']),
            'created_at': comment['created_at'],
            'message': 'Comment added'
        }


@app.delete("/api/community/posts/{post_id}")
async def delete_post(
    post_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a post (soft delete)"""
    user_id = current_user['id']
    is_admin = current_user.get('role') in ('admin', 'super_admin')
    
    async with db_pool.acquire() as conn:
        post = await conn.fetchrow(
            "SELECT author_user_id FROM community_posts WHERE id = $1",
            post_id
        )
        
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        
        if post['author_user_id'] != user_id and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        await conn.execute("""
            UPDATE community_posts SET is_deleted = true WHERE id = $1
        """, post_id)
        
        await conn.execute("""
            INSERT INTO audit_logs (actor_user_id, action, target_type, target_id, payload_json)
            VALUES ($1, 'COMMUNITY_POST_DELETE', 'community_post', $2, '{}')
        """, user_id, post_id)
        
        return {'message': 'Post deleted'}


# Admin endpoints
@app.post("/api/admin/community/posts/{post_id}/pin")
async def pin_post(
    post_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Pin/unpin a post (admin only)"""
    if current_user.get('role') not in ('admin', 'super_admin'):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with db_pool.acquire() as conn:
        result = await conn.fetchrow("""
            UPDATE community_posts 
            SET is_pinned = NOT is_pinned
            WHERE id = $1
            RETURNING is_pinned
        """, post_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Post not found")
        
        return {'is_pinned': result['is_pinned']}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "community"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)

