"""
Reel creation and management endpoints
"""

import logging
import os
import tempfile
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.user import User
from ..models.project import (
    ReelCreate, ReelResponse, SegmentResponse, 
    SourceVideo, Segment, Reel
)
from ..services.youtube_service import YouTubeService
from ..services.highlight_detector import HighlightDetector
from ..services.reel_assembler import ReelAssembler
from ..api.auth import get_current_user_dependency

logger = logging.getLogger(__name__)

router = APIRouter()
youtube_service = YouTubeService()
highlight_detector = HighlightDetector()
reel_assembler = ReelAssembler()


@router.post("/detect-highlights", response_model=List[SegmentResponse])
async def detect_highlights(
    video_id: str,
    target_duration: int = 30,
    max_segments: int = 5,
    current_user: User = Depends(get_current_user_dependency)
):
    """Detect highlights in a video"""
    try:
        # Get video details
        video = youtube_service.get_video_details(video_id)
        if not video:
            raise HTTPException(
                status_code=404,
                detail="Video not found"
            )
        
        # Download video (in a real implementation, you would use yt-dlp)
        # For now, we'll simulate this
        video_path = await _download_video(video_id)
        
        if not video_path or not os.path.exists(video_path):
            raise HTTPException(
                status_code=500,
                detail="Failed to download video"
            )
        
        # Detect highlights
        segments = highlight_detector.detect_highlights(
            video_path=video_path,
            target_duration=target_duration,
            max_segments=max_segments
        )
        
        # Clean up downloaded video
        try:
            os.remove(video_path)
        except:
            pass
        
        return segments
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Highlight detection error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Highlight detection failed: {str(e)}"
        )


@router.post("/compose", response_model=ReelResponse)
async def compose_reel(
    reel_data: ReelCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Compose a reel from selected segments"""
    try:
        # Create reel record
        reel = Reel(
            project_id=reel_data.project_id,
            name=reel_data.name,
            segments=reel_data.segments,
            length_seconds=reel_data.length_seconds,
            style=reel_data.style,
            captioned=reel_data.captioned
        )
        
        db.add(reel)
        db.commit()
        db.refresh(reel)
        
        # Start background task to assemble reel
        background_tasks.add_task(
            _assemble_reel_background,
            reel.id,
            reel_data.segments,
            reel_data.style,
            reel_data.captioned
        )
        
        return ReelResponse.from_orm(reel)
        
    except Exception as e:
        logger.error(f"Compose reel error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to compose reel: {str(e)}"
        )


@router.get("/reels", response_model=List[ReelResponse])
async def get_user_reels(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Get all reels for the current user"""
    try:
        # Get user's projects
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        # Get reels for user's projects
        reels = db.query(Reel).filter(Reel.project_id.in_(project_ids)).all()
        return [ReelResponse.from_orm(reel) for reel in reels]
        
    except Exception as e:
        logger.error(f"Get reels error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get reels: {str(e)}"
        )


@router.get("/reels/{reel_id}", response_model=ReelResponse)
async def get_reel(
    reel_id: int,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Get a specific reel"""
    try:
        # Get user's projects
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        # Get reel
        reel = db.query(Reel).filter(
            Reel.id == reel_id,
            Reel.project_id.in_(project_ids)
        ).first()
        
        if not reel:
            raise HTTPException(
                status_code=404,
                detail="Reel not found"
            )
        
        return ReelResponse.from_orm(reel)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get reel error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get reel: {str(e)}"
        )


@router.post("/reels/{reel_id}/export")
async def export_reel(
    reel_id: int,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Export a reel (download link)"""
    try:
        # Get reel
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        reel = db.query(Reel).filter(
            Reel.id == reel_id,
            Reel.project_id.in_(project_ids)
        ).first()
        
        if not reel:
            raise HTTPException(
                status_code=404,
                detail="Reel not found"
            )
        
        if not reel.export_path or not os.path.exists(reel.export_path):
            raise HTTPException(
                status_code=404,
                detail="Reel not yet exported or file not found"
            )
        
        # In a real implementation, you would generate a signed URL for download
        return {
            "download_url": f"/api/reels/{reel_id}/download",
            "file_size": os.path.getsize(reel.export_path),
            "exported_at": reel.updated_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export reel error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export reel: {str(e)}"
        )


async def _download_video(video_id: str) -> Optional[str]:
    """Download video from YouTube (placeholder implementation)"""
    # In a real implementation, you would use yt-dlp or similar
    # For now, return None to indicate download not implemented
    logger.warning("Video download not implemented - using placeholder")
    return None


async def _assemble_reel_background(
    reel_id: int,
    segments: List[dict],
    style: str,
    captioned: bool
):
    """Background task to assemble reel"""
    try:
        # This is a placeholder implementation
        # In a real app, you would:
        # 1. Download the source videos
        # 2. Extract the segments
        # 3. Assemble them into a reel
        # 4. Update the database with the export path
        
        logger.info(f"Assembling reel {reel_id} in background")
        
        # Simulate processing time
        import time
        time.sleep(5)
        
        # Update reel status (in real implementation)
        logger.info(f"Reel {reel_id} assembly completed")
        
    except Exception as e:
        logger.error(f"Background reel assembly error: {e}")
