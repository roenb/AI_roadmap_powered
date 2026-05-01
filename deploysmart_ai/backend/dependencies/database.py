import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from ..database.async_session import AsyncSessionLocal

logger = logging.getLogger(__name__)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to provide an async database session."""
    session = AsyncSessionLocal()
    try:
        yield session
        # Commit implicitly happens on success in the router, but manual commit here for safety
        # In FastAPI, usually commit is done in router if no exception is raised
        await session.commit()
    except Exception as e:
        logger.error(f"Database transaction error, rolling back: {e}", exc_info=True);
        await session.rollback()
        raise
    finally:
        await session.close()
