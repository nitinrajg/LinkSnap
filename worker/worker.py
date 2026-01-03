"""
Analytics Worker - Processes click events from Redis queue
This worker runs independently and updates click statistics asynchronously.
"""
import redis
import json
import psycopg2
import time
import logging
import signal
import sys
from datetime import datetime
from pydantic_settings import BaseSettings, SettingsConfigDict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Worker configuration from environment variables"""
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)
    
    postgres_user: str = "urlshortener"
    postgres_password: str = "securepassword123"
    postgres_db: str = "urlshortener"
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    redis_host: str = "redis"
    redis_port: int = 6379


settings = Settings()

# Global flag for graceful shutdown
shutdown_flag = False


def signal_handler(signum, frame):
    """
    Handle shutdown signals (SIGTERM, SIGINT) for graceful termination.
    Docker sends SIGTERM when stopping containers.
    """
    global shutdown_flag
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_flag = True


# Register signal handlers
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)


def get_db_connection(max_retries=5, retry_delay=5):
    """
    Establish PostgreSQL connection with retry logic.
    
    Args:
        max_retries: Maximum connection attempts
        retry_delay: Seconds between retries
    
    Returns:
        psycopg2 connection object
    """
    for attempt in range(max_retries):
        try:
            logger.info(f"Attempting database connection (attempt {attempt + 1}/{max_retries})...")
            conn = psycopg2.connect(
                host=settings.postgres_host,
                port=settings.postgres_port,
                database=settings.postgres_db,
                user=settings.postgres_user,
                password=settings.postgres_password
            )
            logger.info("✓ Database connection established")
            return conn
        except Exception as e:
            logger.error(f"✗ Database connection failed: {e}")
            if attempt < max_retries - 1:
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                raise


def get_redis_connection(max_retries=5, retry_delay=5):
    """
    Establish Redis connection with retry logic.
    
    Args:
        max_retries: Maximum connection attempts
        retry_delay: Seconds between retries
    
    Returns:
        Redis client object
    """
    for attempt in range(max_retries):
        try:
            logger.info(f"Attempting Redis connection (attempt {attempt + 1}/{max_retries})...")
            r = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                decode_responses=True
            )
            r.ping()
            logger.info("✓ Redis connection established")
            return r
        except Exception as e:
            logger.error(f"✗ Redis connection failed: {e}")
            if attempt < max_retries - 1:
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                raise


def update_click_count(db_conn, short_code: str):
    """
    Update click count and last accessed timestamp in database.
    
    Args:
        db_conn: Database connection
        short_code: The short URL identifier
    """
    try:
        cursor = db_conn.cursor()
        
        # Update click count and last accessed timestamp
        # This SQL query increments the counter and updates the timestamp atomically
        query = """
            UPDATE urls 
            SET click_count = click_count + 1,
                last_accessed = %s
            WHERE short_code = %s
        """
        
        cursor.execute(query, (datetime.now(), short_code))
        db_conn.commit()
        
        if cursor.rowcount > 0:
            logger.info(f"✓ Updated analytics for {short_code}")
        else:
            logger.warning(f"✗ Short code not found: {short_code}")
        
        cursor.close()
        
    except Exception as e:
        logger.error(f"Error updating click count: {e}")
        db_conn.rollback()


def process_events(redis_conn, db_conn):
    """
    Main event processing loop - subscribes to Redis channel and processes events.
    
    Args:
        redis_conn: Redis connection
        db_conn: Database connection
    """
    # Subscribe to analytics channel
    pubsub = redis_conn.pubsub()
    pubsub.subscribe("analytics")
    
    logger.info("🎧 Listening for analytics events...")
    
    # Process events until shutdown signal
    for message in pubsub.listen():
        # Check for shutdown signal
        if shutdown_flag:
            logger.info("Shutdown requested, stopping event processing...")
            break
        
        # Skip subscription confirmation messages
        if message['type'] != 'message':
            continue
        
        try:
            # Parse event data
            event_data = json.loads(message['data'])
            event_type = event_data.get('event_type')
            short_code = event_data.get('short_code')
            
            logger.info(f"📊 Received {event_type} event for {short_code}")
            
            # Process click events
            if event_type == 'click' and short_code:
                update_click_count(db_conn, short_code)
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in event: {e}")
        except Exception as e:
            logger.error(f"Error processing event: {e}")
    
    # Cleanup
    pubsub.unsubscribe("analytics")
    pubsub.close()


def main():
    """
    Main worker function - establishes connections and starts event processing.
    """
    logger.info("🚀 Starting Analytics Worker...")
    
    try:
        # Establish connections
        redis_conn = get_redis_connection()
        db_conn = get_db_connection()
        
        # Process events (blocking call)
        process_events(redis_conn, db_conn)
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    
    finally:
        # Cleanup connections
        logger.info("🧹 Cleaning up connections...")
        if 'db_conn' in locals():
            db_conn.close()
            logger.info("✓ Database connection closed")
        if 'redis_conn' in locals():
            redis_conn.close()
            logger.info("✓ Redis connection closed")
        
        logger.info("⏹️  Worker stopped gracefully")


if __name__ == "__main__":
    main()
