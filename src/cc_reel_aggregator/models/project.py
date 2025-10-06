"""
Project and media models
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel

Base = declarative_base()


class Project(Base):
    """Project model for search queries and filters"""
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String, nullable=False)
    query = Column(String, nullable=False)
    filters = Column(JSON)  # interest, duration, region, published_after, language
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SourceVideo(Base):
    """Source video model from YouTube"""
    __tablename__ = "source_videos"
    
    id = Column(String, primary_key=True)  # YouTube video ID
    title = Column(String, nullable=False)
    channel = Column(String, nullable=False)
    channel_id = Column(String, nullable=False)
    description = Column(Text)
    license = Column(String, nullable=False)  # creativeCommon
    views = Column(Integer, default=0)
    duration_seconds = Column(Integer, nullable=False)
    published_at = Column(DateTime, nullable=False)
    thumbnail_url = Column(String)
    video_url = Column(String, nullable=False)
    region_code = Column(String)
    language = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class Segment(Base):
    """Video segment model for highlights"""
    __tablename__ = "segments"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(String, nullable=False, index=True)  # YouTube video ID
    start_seconds = Column(Float, nullable=False)
    end_seconds = Column(Float, nullable=False)
    score = Column(Float, nullable=False)  # 0.0 to 1.0
    reason = Column(String)  # audio_energy_peak, scene_change, comment_density, etc.
    created_at = Column(DateTime, default=datetime.utcnow)


class Reel(Base):
    """Generated reel model"""
    __tablename__ = "reels"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, nullable=False, index=True)
    name = Column(String, nullable=False)
    segments = Column(JSON)  # List of segment IDs and timestamps
    length_seconds = Column(Integer, nullable=False)
    style = Column(String, default="clean")  # clean, captioned, blurred_bg
    captioned = Column(Boolean, default=False)
    export_path = Column(String)  # S3 path or local path
    provenance = Column(JSON)  # Attribution and source information
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PublishJob(Base):
    """Publishing job model"""
    __tablename__ = "publish_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    reel_id = Column(Integer, nullable=False, index=True)
    platform = Column(String, nullable=False)  # youtube, instagram, facebook, snapchat
    status = Column(String, default="queued")  # queued, uploading, published, error
    remote_id = Column(String)  # Platform-specific ID after upload
    publish_metadata = Column(JSON)  # Title, description, hashtags, etc.
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Pydantic models for API
class ProjectCreate(BaseModel):
    name: str
    query: str
    filters: Dict[str, Any]


class ProjectResponse(BaseModel):
    id: int
    user_id: int
    name: str
    query: str
    filters: Dict[str, Any]
    created_at: datetime
    
    class Config:
        from_attributes = True


class SourceVideoResponse(BaseModel):
    id: str
    title: str
    channel: str
    channel_id: str
    description: Optional[str]
    license: str
    views: int
    duration_seconds: int
    published_at: datetime
    thumbnail_url: Optional[str]
    video_url: str
    region_code: Optional[str]
    language: Optional[str]
    
    class Config:
        from_attributes = True


class SegmentResponse(BaseModel):
    id: int
    source_id: str
    start_seconds: float
    end_seconds: float
    score: float
    reason: Optional[str]
    
    class Config:
        from_attributes = True


class ReelCreate(BaseModel):
    name: str
    project_id: int
    segments: List[Dict[str, Any]]
    length_seconds: int
    style: str = "clean"
    captioned: bool = False


class ReelResponse(BaseModel):
    id: int
    project_id: int
    name: str
    segments: List[Dict[str, Any]]
    length_seconds: int
    style: str
    captioned: bool
    export_path: Optional[str]
    provenance: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class PublishJobCreate(BaseModel):
    reel_id: int
    platform: str
    publish_metadata: Dict[str, Any]


class PublishJobResponse(BaseModel):
    id: int
    reel_id: int
    platform: str
    status: str
    remote_id: Optional[str]
    publish_metadata: Dict[str, Any]
    error_message: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True
