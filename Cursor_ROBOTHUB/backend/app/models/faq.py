"""
FAQ Model
"""
from sqlalchemy import Column, String, Text, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import uuid

from app.core.database import Base


class FAQ(Base):
    __tablename__ = "faqs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    category = Column(String(50), nullable=False, index=True)
    question = Column(String(500), nullable=False)
    answer = Column(Text, nullable=False)
    
    sort_order = Column(Integer, default=0)
    active = Column(Boolean, default=True)
    
    @classmethod
    async def get_all(
        cls,
        db: AsyncSession,
        category: Optional[str] = None
    ) -> List["FAQ"]:
        query = select(cls).where(cls.active == True)
        if category:
            query = query.where(cls.category == category)
        query = query.order_by(cls.sort_order)
        result = await db.execute(query)
        return result.scalars().all()

