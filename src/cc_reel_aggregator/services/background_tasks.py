"""
Background tasks for Celery
"""

import logging
from celery import current_task
from ..core.celery import celery_app
from ..services.highlight_detector import HighlightDetector
from ..services.reel_assembler import ReelAssembler
from ..services.publisher import Publisher

logger = logging.getLogger(__name__)


@celery_app.task(bind=True)
def detect_highlights_task(self, video_path: str, target_duration: int = 30, max_segments: int = 5):
    """Background task to detect highlights in a video"""
    try:
        # Update task status
        self.update_state(state='PROGRESS', meta={'status': 'Detecting highlights...'})
        
        # Initialize highlight detector
        detector = HighlightDetector()
        
        # Detect highlights
        segments = detector.detect_highlights(
            video_path=video_path,
            target_duration=target_duration,
            max_segments=max_segments
        )
        
        return {
            'status': 'completed',
            'segments': [
                {
                    'start_seconds': seg.start_seconds,
                    'end_seconds': seg.end_seconds,
                    'score': seg.score,
                    'reason': seg.reason
                }
                for seg in segments
            ]
        }
        
    except Exception as e:
        logger.error(f"Highlight detection task failed: {e}")
        self.update_state(
            state='FAILURE',
            meta={'status': 'failed', 'error': str(e)}
        )
        raise


@celery_app.task(bind=True)
def assemble_reel_task(self, reel_id: int, segments: list, style: str = "clean", captioned: bool = False):
    """Background task to assemble a reel"""
    try:
        # Update task status
        self.update_state(state='PROGRESS', meta={'status': 'Assembling reel...'})
        
        # Initialize reel assembler
        assembler = ReelAssembler()
        
        # This is a placeholder - in a real implementation, you would:
        # 1. Download the source videos
        # 2. Extract the segments
        # 3. Assemble them into a reel
        # 4. Update the database with the export path
        
        # Simulate processing
        import time
        time.sleep(10)
        
        return {
            'status': 'completed',
            'reel_id': reel_id,
            'export_path': f'/tmp/reel_{reel_id}.mp4'
        }
        
    except Exception as e:
        logger.error(f"Reel assembly task failed: {e}")
        self.update_state(
            state='FAILURE',
            meta={'status': 'failed', 'error': str(e)}
        )
        raise


@celery_app.task(bind=True)
def publish_reel_task(self, reel_id: int, platform: str, metadata: dict, oauth_tokens: dict):
    """Background task to publish a reel to a platform"""
    try:
        # Update task status
        self.update_state(state='PROGRESS', meta={'status': f'Publishing to {platform}...'})
        
        # Initialize publisher
        publisher = Publisher()
        
        # Get reel export path from database
        # This is a placeholder - in a real implementation, you would query the database
        
        # Publish reel
        result = await publisher.publish_reel(
            reel_path=f'/tmp/reel_{reel_id}.mp4',
            platform=platform,
            metadata=metadata,
            oauth_tokens=oauth_tokens
        )
        
        return {
            'status': 'completed',
            'reel_id': reel_id,
            'platform': platform,
            'remote_id': result.remote_id,
            'error_message': result.error_message
        }
        
    except Exception as e:
        logger.error(f"Publish reel task failed: {e}")
        self.update_state(
            state='FAILURE',
            meta={'status': 'failed', 'error': str(e)}
        )
        raise


@celery_app.task(bind=True)
def cleanup_temp_files_task(self, file_paths: list):
    """Background task to clean up temporary files"""
    try:
        from ..utils.file_utils import cleanup_temp_files
        
        cleanup_temp_files(file_paths)
        
        return {
            'status': 'completed',
            'cleaned_files': len(file_paths)
        }
        
    except Exception as e:
        logger.error(f"Cleanup task failed: {e}")
        self.update_state(
            state='FAILURE',
            meta={'status': 'failed', 'error': str(e)}
        )
        raise
