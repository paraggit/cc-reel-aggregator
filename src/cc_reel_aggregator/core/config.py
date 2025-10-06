"""
Configuration settings for CC Reel Aggregator
"""

from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = "postgresql://user:password@localhost/cc_reel_aggregator"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # YouTube API
    youtube_api_key: str = "demo_key"
    youtube_client_id: str = "demo_client_id"
    youtube_client_secret: str = "demo_client_secret"
    
    # Social Media APIs
    instagram_app_id: Optional[str] = None
    instagram_app_secret: Optional[str] = None
    facebook_app_id: Optional[str] = None
    facebook_app_secret: Optional[str] = None
    snapchat_client_id: Optional[str] = None
    snapchat_client_secret: Optional[str] = None
    
    # AWS S3
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    s3_bucket: str = "cc-reel-aggregator"
    
    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Media Processing
    max_video_duration: int = 3600  # 1 hour
    max_reel_duration: int = 60  # 1 minute
    min_reel_duration: int = 15  # 15 seconds
    temp_dir: str = "/tmp/cc_reel_aggregator"
    
    # API Limits
    youtube_quota_limit: int = 10000
    max_concurrent_jobs: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
