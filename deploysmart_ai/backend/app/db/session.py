from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Generator
from ..core.config import settings

# Engine setup for the persistent data lake
engine = create_engine(
    settings.DATABASE_URL, 
    pool_pre_ping=True,
    echo=False
)

# Factory for individual database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all AGI-related models
Base = declarative_base()

# FIX: Implementation of the missing 'get_session' generator
def get_session() -> Generator:
    """
    Dependency for FastAPI routes to provide a database session.
    Per 2025-12-30: Ensures transactional integrity for backpropagation state storage.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        # Ensures the connection is returned to the pool even if a magnification error occurs
        db.close()

def init_db():
    """
    Initializes schema. Required for bootstrapping the AGI environment.
    """
    from ..models import user  # noqa
    Base.metadata.create_all(bind=engine)