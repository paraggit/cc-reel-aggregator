"""
Publishing endpoints
"""

import logging
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.user import User
from ..models.project import (
    PublishJobCreate, PublishJobResponse, Reel, PublishJob
)
from ..services.publisher import Publisher
from ..api.auth import get_current_user_dependency

logger = logging.getLogger(__name__)

router = APIRouter()
publisher = Publisher()


@router.post("/jobs", response_model=PublishJobResponse)
async def create_publish_job(
    job_data: PublishJobCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Create a new publishing job"""
    try:
        # Verify reel exists and belongs to user
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        reel = db.query(Reel).filter(
            Reel.id == job_data.reel_id,
            Reel.project_id.in_(project_ids)
        ).first()
        
        if not reel:
            raise HTTPException(
                status_code=404,
                detail="Reel not found"
            )
        
        if not reel.export_path:
            raise HTTPException(
                status_code=400,
                detail="Reel not yet exported"
            )
        
        # Create publish job
        publish_job = PublishJob(
            reel_id=job_data.reel_id,
            platform=job_data.platform,
            status="queued",
            metadata=job_data.metadata
        )
        
        db.add(publish_job)
        db.commit()
        db.refresh(publish_job)
        
        # Start background publishing task
        background_tasks.add_task(
            _publish_reel_background,
            publish_job.id,
            reel.export_path,
            job_data.platform,
            job_data.metadata
        )
        
        return PublishJobResponse.from_orm(publish_job)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create publish job error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create publish job: {str(e)}"
        )


@router.post("/jobs/batch", response_model=List[PublishJobResponse])
async def create_batch_publish_jobs(
    reel_id: int,
    platforms: List[str],
    metadata: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Create multiple publishing jobs for different platforms"""
    try:
        # Verify reel exists and belongs to user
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
        
        if not reel.export_path:
            raise HTTPException(
                status_code=400,
                detail="Reel not yet exported"
            )
        
        # Create publish jobs for each platform
        jobs = []
        for platform in platforms:
            publish_job = PublishJob(
                reel_id=reel_id,
                platform=platform,
                status="queued",
                metadata=metadata
            )
            
            db.add(publish_job)
            jobs.append(publish_job)
        
        db.commit()
        
        # Refresh all jobs to get IDs
        for job in jobs:
            db.refresh(job)
        
        # Start background publishing tasks
        for job in jobs:
            background_tasks.add_task(
                _publish_reel_background,
                job.id,
                reel.export_path,
                job.platform,
                job.metadata
            )
        
        return [PublishJobResponse.from_orm(job) for job in jobs]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create batch publish jobs error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create batch publish jobs: {str(e)}"
        )


@router.get("/jobs", response_model=List[PublishJobResponse])
async def get_publish_jobs(
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Get all publishing jobs for the current user"""
    try:
        # Get user's projects
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        # Get user's reels
        user_reels = db.query(Reel).filter(Reel.project_id.in_(project_ids)).all()
        reel_ids = [r.id for r in user_reels]
        
        # Get publish jobs
        jobs = db.query(PublishJob).filter(PublishJob.reel_id.in_(reel_ids)).all()
        return [PublishJobResponse.from_orm(job) for job in jobs]
        
    except Exception as e:
        logger.error(f"Get publish jobs error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get publish jobs: {str(e)}"
        )


@router.get("/jobs/{job_id}", response_model=PublishJobResponse)
async def get_publish_job(
    job_id: int,
    current_user: User = Depends(get_current_user_dependency),
    db: Session = Depends(get_db)
):
    """Get a specific publishing job"""
    try:
        # Get user's projects
        from ..models.project import Project
        user_projects = db.query(Project).filter(Project.user_id == current_user.id).all()
        project_ids = [p.id for p in user_projects]
        
        # Get user's reels
        user_reels = db.query(Reel).filter(Reel.project_id.in_(project_ids)).all()
        reel_ids = [r.id for r in user_reels]
        
        # Get publish job
        job = db.query(PublishJob).filter(
            PublishJob.id == job_id,
            PublishJob.reel_id.in_(reel_ids)
        ).first()
        
        if not job:
            raise HTTPException(
                status_code=404,
                detail="Publish job not found"
            )
        
        return PublishJobResponse.from_orm(job)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get publish job error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get publish job: {str(e)}"
        )


@router.get("/platforms")
async def get_supported_platforms():
    """Get list of supported publishing platforms"""
    return {
        "platforms": [
            {
                "id": "youtube",
                "name": "YouTube Shorts",
                "description": "Publish to YouTube Shorts",
                "max_duration": 60,
                "max_file_size": "100MB"
            },
            {
                "id": "instagram",
                "name": "Instagram Reels",
                "description": "Publish to Instagram Reels",
                "max_duration": 90,
                "max_file_size": "100MB"
            },
            {
                "id": "facebook",
                "name": "Facebook Reels",
                "description": "Publish to Facebook Reels",
                "max_duration": 90,
                "max_file_size": "100MB"
            },
            {
                "id": "snapchat",
                "name": "Snapchat Spotlight",
                "description": "Publish to Snapchat Spotlight",
                "max_duration": 60,
                "max_file_size": "100MB"
            }
        ]
    }


async def _publish_reel_background(
    job_id: int,
    reel_path: str,
    platform: str,
    metadata: Dict[str, Any]
):
    """Background task to publish reel"""
    try:
        # Update job status to uploading
        from ..core.database import SessionLocal
        db = SessionLocal()
        
        job = db.query(PublishJob).filter(PublishJob.id == job_id).first()
        if job:
            job.status = "uploading"
            db.commit()
        
        # Get OAuth tokens (placeholder - in real implementation)
        oauth_tokens = {}  # Would get from user's platform accounts
        
        # Publish reel
        result = await publisher.publish_reel(
            reel_path=reel_path,
            platform=platform,
            metadata=metadata,
            oauth_tokens=oauth_tokens
        )
        
        # Update job status
        if job:
            job.status = result.status
            job.remote_id = result.remote_id
            job.error_message = result.error_message
            db.commit()
        
        db.close()
        
    except Exception as e:
        logger.error(f"Background publishing error: {e}")
        
        # Update job status to error
        try:
            from ..core.database import SessionLocal
            db = SessionLocal()
            job = db.query(PublishJob).filter(PublishJob.id == job_id).first()
            if job:
                job.status = "error"
                job.error_message = str(e)
                db.commit()
            db.close()
        except:
            pass
