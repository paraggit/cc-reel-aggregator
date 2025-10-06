"""
Video search endpoints
"""

import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.user import User
from ..models.project import ProjectCreate, ProjectResponse, SourceVideoResponse
from ..services.youtube_service import YouTubeService
from ..api.auth import get_current_user_dependency

logger = logging.getLogger(__name__)

router = APIRouter()
youtube_service = YouTubeService()


@router.post("/videos", response_model=List[SourceVideoResponse])
async def search_videos(
    query: str,
    interest_category: Optional[str] = Query(None, description="Interest category filter"),
    duration: Optional[str] = Query(None, description="Duration filter (short, medium, long)"),
    published_after: Optional[datetime] = Query(None, description="Published after date"),
    region_code: Optional[str] = Query(None, description="Region code (e.g., IN, US)"),
    language: Optional[str] = Query(None, description="Language code (e.g., en, hi)"),
    max_results: int = Query(50, description="Maximum number of results"),
    current_user: User = Depends(get_current_user_dependency)
):
    """Search for Creative Commons videos on YouTube"""
    try:
        videos = youtube_service.search_cc_videos(
            query=query,
            interest_category=interest_category,
            duration=duration,
            published_after=published_after,
            region_code=region_code,
            language=language,
            max_results=max_results
        )
        
        return videos
        
    except Exception as e:
        logger.error(f"Video search error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Video search failed: {str(e)}"
        )


@router.get("/videos/{video_id}", response_model=SourceVideoResponse)
async def get_video_details(
    video_id: str,
    current_user: User = Depends(get_current_user_dependency)
):
    """Get detailed information for a specific video"""
    try:
        video = youtube_service.get_video_details(video_id)
        if not video:
            raise HTTPException(
                status_code=404,
                detail="Video not found"
            )
        
        return video
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get video details error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get video details: {str(e)}"
        )


@router.post("/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Create a new search project"""
    try:
        # Create project in database
        from ..models.project import Project
        project = Project(
            user_id=current_user.id,
            name=project_data.name,
            query=project_data.query,
            filters=project_data.filters
        )
        
        db.add(project)
        db.commit()
        db.refresh(project)
        
        return ProjectResponse.from_orm(project)
        
    except Exception as e:
        logger.error(f"Create project error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create project: {str(e)}"
        )


@router.get("/projects", response_model=List[ProjectResponse])
async def get_user_projects(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Get all projects for the current user"""
    try:
        from ..models.project import Project
        projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        return [ProjectResponse.from_orm(project) for project in projects]
        
    except Exception as e:
        logger.error(f"Get projects error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get projects: {str(e)}"
        )


@router.get("/categories")
async def get_interest_categories():
    """Get available interest categories"""
    return {
        "categories": [
            "movies", "sports", "gaming", "news", "travel", "music",
            "education", "comedy", "tech", "fashion", "food", "other"
        ]
    }


@router.get("/duration-filters")
async def get_duration_filters():
    """Get available duration filters"""
    return {
        "filters": [
            {"value": "short", "label": "Short (< 4 minutes)"},
            {"value": "medium", "label": "Medium (4-20 minutes)"},
            {"value": "long", "label": "Long (> 20 minutes)"}
        ]
    }
