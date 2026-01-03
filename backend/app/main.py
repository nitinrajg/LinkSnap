"""
FastAPI URL Shortener Application
Main API entry point with endpoints for URL operations.
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional
import string
import random
import logging
from datetime import datetime

from .database import get_db, init_db
from .models import URL
from .redis_client import redis_client
from .config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="URL Shortener API",
    description="Production-ready URL shortener with Redis caching and analytics",
    version="1.0.0"
)


# Pydantic models for request/response validation
class URLCreate(BaseModel):
    """Request model for creating a short URL"""
    url: HttpUrl  # Validates that it's a proper URL
    custom_code: Optional[str] = Field(None, min_length=3, max_length=20, pattern="^[a-zA-Z0-9_-]+$")


class URLResponse(BaseModel):
    """Response model for URL creation"""
    short_url: str
    original_url: str
    short_code: str


class URLStats(BaseModel):
    """Response model for URL statistics"""
    short_code: str
    original_url: str
    created_at: datetime
    click_count: int
    last_accessed: Optional[datetime] = None


# Application lifecycle events
@app.on_event("startup")
async def startup_event():
    """
    Initialize database and connections on application startup.
    This runs once when the FastAPI app starts.
    """
    logger.info("🚀 Starting URL Shortener API...")
    init_db()
    logger.info("✓ Application ready!")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    logger.info("⏹️  Shutting down gracefully...")


# Helper functions
def generate_short_code(length: int = 6) -> str:
    """
    Generate a random short code using alphanumeric characters.
    
    Args:
        length: Length of the short code (default 6 characters)
    
    Returns:
        Random string of specified length
    """
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


def get_unique_short_code(db: Session, custom_code: Optional[str] = None) -> str:
    """
    Generate or validate a unique short code.
    
    Args:
        db: Database session
        custom_code: Optional custom code requested by user
    
    Returns:
        Unique short code
    
    Raises:
        HTTPException: If custom code is already taken
    """
    if custom_code:
        # Check if custom code is available
        existing = db.query(URL).filter(URL.short_code == custom_code).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Short code '{custom_code}' is already taken"
            )
        return custom_code
    
    # Generate random code until we find a unique one
    max_attempts = 10
    for _ in range(max_attempts):
        code = generate_short_code()
        existing = db.query(URL).filter(URL.short_code == code).first()
        if not existing:
            return code
    
    # If we couldn't find a unique code, use a longer one
    return generate_short_code(length=8)


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "service": "URL Shortener API",
        "version": "1.0.0",
        "endpoints": {
            "shorten": "POST /shorten",
            "redirect": "GET /{short_code}",
            "stats": "GET /stats/{short_code}",
            "health": "GET /health"
        }
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint for Docker health monitoring.
    Returns 200 if service is healthy.
    """
    return {"status": "healthy", "service": "url-shortener"}


@app.post("/shorten", response_model=URLResponse, status_code=status.HTTP_201_CREATED)
async def shorten_url(url_data: URLCreate, db: Session = Depends(get_db)):
    """
    Create a shortened URL.
    
    Process:
    1. Validate the original URL (done by Pydantic)
    2. Generate or validate short code
    3. Save to database
    4. Cache the mapping in Redis
    5. Return short URL
    
    Args:
        url_data: URL creation request
        db: Database session (injected)
    
    Returns:
        URLResponse with short URL and metadata
    """
    try:
        # Get unique short code
        short_code = get_unique_short_code(db, url_data.custom_code)
        
        # Create database entry
        db_url = URL(
            short_code=short_code,
            original_url=str(url_data.url)
        )
        db.add(db_url)
        db.commit()
        db.refresh(db_url)
        
        # Cache in Redis for fast future lookups
        redis_client.cache_url(short_code, str(url_data.url))
        
        logger.info(f"✓ Created short URL: {short_code} -> {url_data.url}")
        
        return URLResponse(
            short_url=f"{settings.base_url}/{short_code}",
            original_url=str(url_data.url),
            short_code=short_code
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating short URL: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create short URL"
        )


@app.get("/{short_code}")
async def redirect_url(short_code: str, db: Session = Depends(get_db)):
    """
    Redirect to original URL and track analytics.
    
    Process:
    1. Check Redis cache first (fast path)
    2. If not cached, query database
    3. Cache the result for future requests
    4. Publish click event to Redis for async analytics
    5. Redirect user to original URL
    
    Args:
        short_code: The short URL identifier
        db: Database session (injected)
    
    Returns:
        RedirectResponse to original URL
    
    Raises:
        HTTPException 404: If short code not found
    """
    # Try to get from cache first
    cached_url = redis_client.get_cached_url(short_code)
    
    if cached_url:
        # Fast path: Cache hit
        redis_client.publish_click_event(short_code)
        logger.info(f"✓ Redirecting {short_code} (cached)")
        return RedirectResponse(url=cached_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    
    # Slow path: Cache miss, query database
    url = db.query(URL).filter(URL.short_code == short_code).first()
    
    if not url:
        logger.warning(f"✗ Short code not found: {short_code}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found"
        )
    
    # Cache for future requests
    redis_client.cache_url(short_code, url.original_url)
    
    # Publish analytics event (async processing by worker)
    redis_client.publish_click_event(short_code)
    
    logger.info(f"✓ Redirecting {short_code} (database)")
    return RedirectResponse(url=url.original_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


@app.get("/stats/{short_code}", response_model=URLStats)
async def get_stats(short_code: str, db: Session = Depends(get_db)):
    """
    Get statistics for a shortened URL.
    
    Args:
        short_code: The short URL identifier
        db: Database session (injected)
    
    Returns:
        URLStats with click count and metadata
    
    Raises:
        HTTPException 404: If short code not found
    """
    url = db.query(URL).filter(URL.short_code == short_code).first()
    
    if not url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found"
        )
    
    return URLStats(
        short_code=url.short_code,
        original_url=url.original_url,
        created_at=url.created_at,
        click_count=url.click_count,
        last_accessed=url.last_accessed
    )


@app.delete("/delete/{short_code}")
async def delete_url(short_code: str, db: Session = Depends(get_db)):
    """
    Delete a shortened URL.
    
    Args:
        short_code: The short URL identifier
        db: Database session (injected)
    
    Returns:
        Success message
    
    Raises:
        HTTPException 404: If short code not found
    """
    url = db.query(URL).filter(URL.short_code == short_code).first()
    
    if not url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Short code '{short_code}' not found"
        )
    
    # Delete from database
    db.delete(url)
    db.commit()
    
    # Delete from cache
    redis_client.delete_cached_url(short_code)
    
    logger.info(f"✓ Deleted short URL: {short_code}")
    return {"message": f"Short URL '{short_code}' deleted successfully"}
