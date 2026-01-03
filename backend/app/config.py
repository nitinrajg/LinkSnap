"""
Configuration settings for the URL Shortener application.
Loads environment variables and provides centralized configuration.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Database configuration
    postgres_user: str = "urlshortener"
    postgres_password: str = "securepassword123"
    postgres_db: str = "urlshortener"
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    
    # Redis configuration
    redis_host: str = "redis"
    redis_port: int = 6379
    
    # Application settings
    base_url: str = "http://localhost"
    cache_ttl: int = 3600  # Cache time-to-live in seconds (1 hour)
    
    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def database_url(self) -> str:
        """Generate PostgreSQL connection URL"""
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    @property
    def redis_url(self) -> str:
        """Generate Redis connection URL"""
        return f"redis://{self.redis_host}:{self.redis_port}"


# Create global settings instance
settings = Settings()
