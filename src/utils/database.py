"""
Database connection and session management.
Handles PostgreSQL + pgvector connection pooling.
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
import logging
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

# Base class for SQLAlchemy models
Base = declarative_base()

# Global engine and session maker
_engine = None
_async_session_maker = None


def get_database_url(
    host: str = "localhost",
    port: int = 5432,
    database: str = "legalrag",
    user: str = "legalrag_user",
    password: str = "legalrag_password"
) -> str:
    """
    Construct async PostgreSQL connection URL.
    
    Args:
        host: Database host
        port: Database port
        database: Database name
        user: Database user
        password: Database password
    
    Returns:
        Connection URL string
    """
    return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{database}"


async def init_db(database_url: str, echo: bool = False):
    """
    Initialize database engine and session maker.
    
    Args:
        database_url: Database connection URL
        echo: Whether to log SQL queries (for debugging)
    """
    global _engine, _async_session_maker
    
    logger.info(f"Initializing database connection to {database_url.split('@')[1]}")
    
    # Create async engine
    _engine = create_async_engine(
        database_url,
        echo=echo,
        pool_pre_ping=True,  # Verify connections before using
        pool_size=10,  # Connection pool size
        max_overflow=20,  # Additional connections when pool is full
        pool_recycle=3600,  # Recycle connections after 1 hour
    )
    
    # Create session maker
    _async_session_maker = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    logger.info("Database connection initialized successfully")


async def close_db():
    """Close database connections."""
    global _engine
    if _engine:
        logger.info("Closing database connections")
        await _engine.dispose()
        logger.info("Database connections closed")


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get async database session.
    
    Usage:
        async with get_session() as session:
            result = await session.execute(query)
    
    Yields:
        AsyncSession instance
    """
    if _async_session_maker is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    async with _async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_session():
    """
    Context manager for database sessions.
    
    Usage:
        async with get_db_session() as session:
            result = await session.execute(query)
    """
    async for session in get_session():
        yield session


async def check_pgvector_extension():
    """
    Verify pgvector extension is installed and enabled.
    
    Returns:
        bool: True if pgvector is available
    """
    try:
        async with get_db_session() as session:
            result = await session.execute(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
            exists = result.scalar()
            
            if exists:
                logger.info("pgvector extension is enabled")
                return True
            else:
                logger.warning("pgvector extension is NOT enabled")
                return False
    except Exception as e:
        logger.error(f"Error checking pgvector extension: {e}")
        return False


async def enable_pgvector_extension():
    """
    Enable pgvector extension in the database.
    Requires superuser privileges.
    """
    try:
        async with get_db_session() as session:
            await session.execute("CREATE EXTENSION IF NOT EXISTS vector")
            logger.info("pgvector extension enabled successfully")
    except Exception as e:
        logger.error(f"Failed to enable pgvector extension: {e}")
        raise
