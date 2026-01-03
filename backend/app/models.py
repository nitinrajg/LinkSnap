"""
Database models using SQLAlchemy ORM.
Defines the URL table structure and relationships.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class URL(Base):
    """
    URL model representing shortened URLs in the database.
    
    Fields:
    - id: Primary key, auto-incrementing
    - short_code: Unique identifier for the shortened URL (e.g., 'abc123')
    - original_url: The full URL to redirect to
    - created_at: Timestamp when the URL was created
    - click_count: Number of times this URL has been accessed
    - last_accessed: Timestamp of the most recent access
    """
    __tablename__ = "urls"
    
    id = Column(Integer, primary_key=True, index=True)
    short_code = Column(String(50), unique=True, nullable=False, index=True)
    original_url = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    click_count = Column(Integer, default=0)
    last_accessed = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<URL(short_code='{self.short_code}', clicks={self.click_count})>"
