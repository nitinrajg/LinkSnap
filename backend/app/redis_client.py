"""
Redis client for caching and message queue functionality.
Handles URL caching and publishing analytics events.
"""
import redis
import json
import logging
from typing import Optional
from .config import settings

# Configure logging
logger = logging.getLogger(__name__)


class RedisClient:
    """
    Redis client wrapper providing caching and pub/sub functionality.
    
    Features:
    - URL caching with TTL
    - Analytics event publishing
    - Connection error handling
    """
    
    def __init__(self):
        """Initialize Redis connection"""
        try:
            self.client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            # Test connection
            self.client.ping()
            logger.info("✓ Redis connection established")
        except Exception as e:
            logger.error(f"✗ Redis connection failed: {e}")
            self.client = None
    
    def get_cached_url(self, short_code: str) -> Optional[str]:
        """
        Retrieve cached original URL by short code.
        
        Args:
            short_code: The short URL identifier
            
        Returns:
            Original URL if cached, None otherwise
        """
        if not self.client:
            return None
        
        try:
            cache_key = f"url:{short_code}"
            cached_url = self.client.get(cache_key)
            if cached_url:
                logger.info(f"✓ Cache HIT for {short_code}")
            else:
                logger.info(f"✗ Cache MISS for {short_code}")
            return cached_url
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            return None
    
    def cache_url(self, short_code: str, original_url: str, ttl: int = None):
        """
        Cache a URL mapping with expiration time.
        
        Args:
            short_code: The short URL identifier
            original_url: The full URL to cache
            ttl: Time-to-live in seconds (defaults to settings.cache_ttl)
        """
        if not self.client:
            return
        
        try:
            cache_key = f"url:{short_code}"
            ttl = ttl or settings.cache_ttl
            self.client.setex(cache_key, ttl, original_url)
            logger.info(f"✓ Cached {short_code} with TTL {ttl}s")
        except Exception as e:
            logger.error(f"Redis set error: {e}")
    
    def delete_cached_url(self, short_code: str):
        """
        Remove a URL from cache (used when URL is updated/deleted).
        
        Args:
            short_code: The short URL identifier
        """
        if not self.client:
            return
        
        try:
            cache_key = f"url:{short_code}"
            self.client.delete(cache_key)
            logger.info(f"✓ Deleted cache for {short_code}")
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
    
    def publish_click_event(self, short_code: str):
        """
        Publish a click event to Redis channel for async processing.
        Worker will consume this event and update analytics.
        
        Args:
            short_code: The short URL identifier that was clicked
        """
        if not self.client:
            return
        
        try:
            event_data = json.dumps({
                "short_code": short_code,
                "event_type": "click"
            })
            self.client.publish("analytics", event_data)
            logger.info(f"✓ Published click event for {short_code}")
        except Exception as e:
            logger.error(f"Redis publish error: {e}")


# Create global Redis client instance
redis_client = RedisClient()
