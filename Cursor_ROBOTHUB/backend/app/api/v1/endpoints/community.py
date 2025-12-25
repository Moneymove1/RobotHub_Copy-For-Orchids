"""
Community Endpoints
Social feed, Groups, Posts, Comments
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user, require_entitlement
from app.models.user import User
from app.models.community import CommunityGroup, Post, Comment, Reaction

router = APIRouter()


# Schemas
class GroupResponse(BaseModel):
    id: str
    name: str
    description: str
    memberCount: int
    isPrivate: bool
    isMember: bool


class CreatePostRequest(BaseModel):
    groupId: str
    content: str
    mediaUrls: List[str] = []


class PostResponse(BaseModel):
    id: str
    groupId: str
    authorId: str
    authorName: str
    authorAvatar: Optional[str]
    content: str
    mediaUrls: List[str]
    likeCount: int
    commentCount: int
    isLiked: bool
    createdAt: datetime


class CommentRequest(BaseModel):
    content: str


class CommentResponse(BaseModel):
    id: str
    postId: str
    authorId: str
    authorName: str
    authorAvatar: Optional[str]
    content: str
    likeCount: int
    isLiked: bool
    createdAt: datetime


# Endpoints
@router.get("/groups", response_model=List[GroupResponse])
async def get_groups(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("community"))
):
    """Get available community groups"""
    groups = await CommunityGroup.get_all(db)
    user_groups = await CommunityGroup.get_user_groups(db, current_user.id)
    user_group_ids = {str(g.id) for g in user_groups}
    
    return [
        GroupResponse(
            id=str(g.id),
            name=g.name,
            description=g.description,
            memberCount=g.member_count,
            isPrivate=g.is_private,
            isMember=str(g.id) in user_group_ids,
        )
        for g in groups
    ]


@router.post("/groups/{group_id}/join")
async def join_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("community"))
):
    """Join a community group"""
    group = await CommunityGroup.get_by_id(db, group_id)
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    
    if group.is_private:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot join private group"
        )
    
    await CommunityGroup.add_member(db, group_id, current_user.id)
    return {"message": "Joined group successfully"}


@router.post("/groups/{group_id}/leave")
async def leave_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Leave a community group"""
    await CommunityGroup.remove_member(db, group_id, current_user.id)
    return {"message": "Left group successfully"}


@router.get("/feed", response_model=List[PostResponse])
async def get_feed(
    groupId: Optional[str] = None,
    limit: int = Query(default=20, le=50),
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("community"))
):
    """Get community feed"""
    if groupId:
        # Check if user is member
        is_member = await CommunityGroup.is_member(db, groupId, current_user.id)
        group = await CommunityGroup.get_by_id(db, groupId)
        if group.is_private and not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group"
            )
        posts = await Post.get_by_group(db, groupId, limit, offset)
    else:
        # Get posts from user's groups
        posts = await Post.get_feed_for_user(db, current_user.id, limit, offset)
    
    user_liked_posts = await Reaction.get_user_liked_posts(db, current_user.id)
    
    return [
        PostResponse(
            id=str(p.id),
            groupId=str(p.group_id),
            authorId=str(p.author_id),
            authorName=f"{p.author.first_name} {p.author.last_name}",
            authorAvatar=p.author.avatar_url,
            content=p.content,
            mediaUrls=p.media_urls or [],
            likeCount=p.like_count,
            commentCount=p.comment_count,
            isLiked=str(p.id) in user_liked_posts,
            createdAt=p.created_at,
        )
        for p in posts
    ]


@router.post("/posts", response_model=PostResponse)
async def create_post(
    request: CreatePostRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_entitlement("community"))
):
    """Create a post"""
    # Check if user is member of group
    is_member = await CommunityGroup.is_member(db, request.groupId, current_user.id)
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this group"
        )
    
    post = Post(
        group_id=request.groupId,
        author_id=current_user.id,
        content=request.content,
        media_urls=request.mediaUrls,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    
    return PostResponse(
        id=str(post.id),
        groupId=str(post.group_id),
        authorId=str(post.author_id),
        authorName=f"{current_user.first_name} {current_user.last_name}",
        authorAvatar=current_user.avatar_url,
        content=post.content,
        mediaUrls=post.media_urls or [],
        likeCount=0,
        commentCount=0,
        isLiked=False,
        createdAt=post.created_at,
    )


@router.post("/posts/{post_id}/like")
async def like_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Like a post"""
    post = await Post.get_by_id(db, post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    existing = await Reaction.get_user_reaction(db, post_id, current_user.id)
    if existing:
        return {"message": "Already liked"}
    
    reaction = Reaction(
        post_id=post_id,
        user_id=current_user.id,
        reaction_type="like",
    )
    db.add(reaction)
    post.like_count += 1
    await db.commit()
    
    return {"message": "Post liked"}


@router.delete("/posts/{post_id}/like")
async def unlike_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Unlike a post"""
    reaction = await Reaction.get_user_reaction(db, post_id, current_user.id)
    if reaction:
        await db.delete(reaction)
        post = await Post.get_by_id(db, post_id)
        post.like_count = max(0, post.like_count - 1)
        await db.commit()
    
    return {"message": "Post unliked"}


@router.get("/posts/{post_id}/comments", response_model=List[CommentResponse])
async def get_comments(
    post_id: str,
    limit: int = Query(default=50, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get post comments"""
    comments = await Comment.get_by_post(db, post_id, limit)
    user_liked_comments = await Reaction.get_user_liked_comments(db, current_user.id)
    
    return [
        CommentResponse(
            id=str(c.id),
            postId=str(c.post_id),
            authorId=str(c.author_id),
            authorName=f"{c.author.first_name} {c.author.last_name}",
            authorAvatar=c.author.avatar_url,
            content=c.content,
            likeCount=c.like_count,
            isLiked=str(c.id) in user_liked_comments,
            createdAt=c.created_at,
        )
        for c in comments
    ]


@router.post("/posts/{post_id}/comments", response_model=CommentResponse)
async def create_comment(
    post_id: str,
    request: CommentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add comment to post"""
    post = await Post.get_by_id(db, post_id)
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )
    
    comment = Comment(
        post_id=post_id,
        author_id=current_user.id,
        content=request.content,
    )
    db.add(comment)
    post.comment_count += 1
    await db.commit()
    await db.refresh(comment)
    
    return CommentResponse(
        id=str(comment.id),
        postId=str(comment.post_id),
        authorId=str(comment.author_id),
        authorName=f"{current_user.first_name} {current_user.last_name}",
        authorAvatar=current_user.avatar_url,
        content=comment.content,
        likeCount=0,
        isLiked=False,
        createdAt=comment.created_at,
    )

