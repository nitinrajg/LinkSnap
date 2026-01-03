"""
Database connection and session management.
Handles PostgreSQL connection with retry logic and connection pooling.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
import time
import logging
from .config import settings
from .models import Base

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database engine with connection pooling
# pool_size: Number of connections to maintain in the pool
# max_overflow: Additional connections allowed beyond pool_size
# pool_pre_ping: Verify connection health before using
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False  # Set to True for SQL query logging
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(max_retries=5, retry_delay=5):
    """
    Initialize database with retry logic.
    Waits for PostgreSQL to be ready before creating tables.
    
    Args:
        max_retries: Maximum number of connection attempts
        retry_delay: Seconds to wait between retries
    """
    for attempt in range(max_retries):
        try:
            logger.info(f"Attempting database connection (attempt {attempt + 1}/{max_retries})...")
            Base.metadata.create_all(bind=engine)
            logger.info("✓ Database initialized successfully!")
            return
        except Exception as e:
            logger.error(f"✗ Database connection failed: {e}")
            if attempt < max_retries - 1:
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                logger.error("Failed to connect to database after all retries")
                raise


def get_db() -> Session:
    """
    Dependency function for FastAPI to get database session.
    Automatically handles session lifecycle (open/close).
    
    Usage in FastAPI endpoints:
        @app.get("/endpoint")
        def my_endpoint(db: Session = Depends(get_db)):
            # Use db here
            pass
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
