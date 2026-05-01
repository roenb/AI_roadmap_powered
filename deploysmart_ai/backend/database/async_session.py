import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from ..database.base import Base # Relative import

# Environment setup
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://user:password@localhost/air_db"
)

# Engine setup
engine = create_async_engine(
    DATABASE_URL, 
    echo=False,  # Set to True for SQL logging
    pool_size=10, 
    max_overflow=20
)

# Session factory
AsyncSessionLocal = sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False,
    autoflush=False
)

async def init_db() -> None:
    """Initializes the database schema (Development/Testing only. Use Alembic for production)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
