"""
Shared Database Connection and Utilities
"""
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

class Database:
    """Database connection manager"""
    
    def __init__(self):
        self.engine = None
        self.session_factory = None
    
    async def initialize(self, database_url: str = None):
        """Initialize database connection"""
        database_url = database_url or os.getenv(
            'DATABASE_URL',
            'postgresql+asyncpg://trading_user:trading_pass@localhost:5432/trading_platform'
        )
        
        self.engine = create_async_engine(
            database_url,
            echo=os.getenv('DB_ECHO', 'False').lower() == 'true',
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600
        )
        
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False
        )
        
        logger.info("Database initialized")
    
    async def close(self):
        """Close database connections"""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connections closed")
    
    def get_session(self) -> AsyncSession:
        """Get a new database session"""
        if not self.session_factory:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self.session_factory()
    
    async def health_check(self) -> bool:
        """Check database connection health"""
        try:
            async with self.get_session() as session:
                await session.execute(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

# Global database instance
db = Database()

