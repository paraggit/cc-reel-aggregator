"""
User and authentication models
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, EmailStr

Base = declarative_base()


class User(Base):
    """User model for database"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    plan = Column(String, default="free")  # free, pro
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(String, default="true")


class PlatformAccount(Base):
    """Platform account model for OAuth tokens"""
    __tablename__ = "platform_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    platform = Column(String, nullable=False)  # youtube, instagram, facebook, snapchat
    oauth_data = Column(JSON)  # access_token, refresh_token, expires_at
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Pydantic models for API
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    plan: str = "free"


class UserResponse(BaseModel):
    id: int
    email: str
    plan: str
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


class PlatformAccountCreate(BaseModel):
    platform: str
    oauth_data: Dict[str, Any]


class PlatformAccountResponse(BaseModel):
    id: int
    user_id: int
    platform: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
