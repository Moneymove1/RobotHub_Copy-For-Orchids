"""
Community Models
Groups, posts, comments, reactions
"""
from sqlalchemy import Column, String, DateTime, Integer, Boolean, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import List, Optional, Set
import uuid

from app.core.database import Base


class CommunityGroup(Base):
    __tablename__ = "community_groups"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    name = Column(String(100), nullable=False)
    description = Column(Text)
    
    member_count = Column(Integer, default=0)
    is_private = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    @classmethod
    async def get_all(cls, db: AsyncSession) -> List["CommunityGroup"]:
        result = await db.execute(
            select(cls).order_by(cls.member_count.desc())
        )
        return result.scalars().all()
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, group_id: str) -> Optional["CommunityGroup"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(group_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_user_groups(cls, db: AsyncSession, user_id: uuid.UUID) -> List["CommunityGroup"]:
        # This would use a junction table in full implementation
        result = await db.execute(
            select(cls).order_by(cls.name)
        )
        return result.scalars().all()
    
    @classmethod
    async def is_member(cls, db: AsyncSession, group_id: str, user_id: uuid.UUID) -> bool:
        # Simplified - would check junction table
        return True
    
    @classmethod
    async def add_member(cls, db: AsyncSession, group_id: str, user_id: uuid.UUID):
        group = await cls.get_by_id(db, group_id)
        if group:
            group.member_count += 1
            await db.commit()
    
    @classmethod
    async def remove_member(cls, db: AsyncSession, group_id: str, user_id: uuid.UUID):
        group = await cls.get_by_id(db, group_id)
        if group:
            group.member_count = max(0, group.member_count - 1)
            await db.commit()


class Post(Base):
    __tablename__ = "posts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id = Column(UUID(as_uuid=True), ForeignKey("community_groups.id"), nullable=False, index=True)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    content = Column(Text, nullable=False)
    media_urls = Column(JSON, default=[])
    
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationship
    author = relationship("User")
    
    @classmethod
    async def get_by_id(cls, db: AsyncSession, post_id: str) -> Optional["Post"]:
        result = await db.execute(
            select(cls).where(cls.id == uuid.UUID(post_id))
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_by_group(
        cls,
        db: AsyncSession,
        group_id: str,
        limit: int = 20,
        offset: int = 0
    ) -> List["Post"]:
        result = await db.execute(
            select(cls).where(
                cls.group_id == uuid.UUID(group_id)
            ).order_by(cls.created_at.desc()).limit(limit).offset(offset)
        )
        return result.scalars().all()
    
    @classmethod
    async def get_feed_for_user(
        cls,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0
    ) -> List["Post"]:
        # Get posts from all groups user is in
        result = await db.execute(
            select(cls).order_by(cls.created_at.desc()).limit(limit).offset(offset)
        )
        return result.scalars().all()


class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id = Column(UUID(as_uuid=True), ForeignKey("posts.id"), nullable=False, index=True)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    content = Column(Text, nullable=False)
    like_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    author = relationship("User")
    
    @classmethod
    async def get_by_post(cls, db: AsyncSession, post_id: str, limit: int = 50) -> List["Comment"]:
        result = await db.execute(
            select(cls).where(
                cls.post_id == uuid.UUID(post_id)
            ).order_by(cls.created_at.asc()).limit(limit)
        )
        return result.scalars().all()


class Reaction(Base):
    __tablename__ = "reactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    post_id = Column(UUID(as_uuid=True), ForeignKey("posts.id"), index=True)
    comment_id = Column(UUID(as_uuid=True), ForeignKey("comments.id"), index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    reaction_type = Column(String(20), default="like")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    @classmethod
    async def get_user_reaction(
        cls,
        db: AsyncSession,
        post_id: str,
        user_id: uuid.UUID
    ) -> Optional["Reaction"]:
        result = await db.execute(
            select(cls).where(
                cls.post_id == uuid.UUID(post_id),
                cls.user_id == user_id
            )
        )
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_user_liked_posts(cls, db: AsyncSession, user_id: uuid.UUID) -> Set[str]:
        result = await db.execute(
            select(cls.post_id).where(
                cls.user_id == user_id,
                cls.post_id != None
            )
        )
        return {str(r) for r in result.scalars().all()}
    
    @classmethod
    async def get_user_liked_comments(cls, db: AsyncSession, user_id: uuid.UUID) -> Set[str]:
        result = await db.execute(
            select(cls.comment_id).where(
                cls.user_id == user_id,
                cls.comment_id != None
            )
        )
        return {str(r) for r in result.scalars().all()}

