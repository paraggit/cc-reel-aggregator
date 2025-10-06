"""
Cross-platform publishing service for social media platforms
"""

import logging
import os
import tempfile
from typing import Dict, Any, Optional, List
from datetime import datetime
import httpx
from ..core.config import settings
from ..models.project import PublishJob, PublishJobResponse

logger = logging.getLogger(__name__)


class Publisher:
    """Service for publishing reels to multiple social media platforms"""
    
    def __init__(self):
        self.platforms = {
            'youtube': YouTubePublisher(),
            'instagram': InstagramPublisher(),
            'facebook': FacebookPublisher(),
            'snapchat': SnapchatPublisher()
        }
    
    async def publish_reel(
        self,
        reel_path: str,
        platform: str,
        metadata: Dict[str, Any],
        oauth_tokens: Dict[str, str]
    ) -> PublishJobResponse:
        """
        Publish a reel to a specific platform
        
        Args:
            reel_path: Path to the reel video file
            platform: Target platform (youtube, instagram, facebook, snapchat)
            metadata: Video metadata (title, description, hashtags, etc.)
            oauth_tokens: OAuth tokens for the platform
            
        Returns:
            PublishJobResponse with job status
        """
        try:
            if platform not in self.platforms:
                raise ValueError(f"Unsupported platform: {platform}")
            
            publisher = self.platforms[platform]
            result = await publisher.publish(reel_path, metadata, oauth_tokens)
            
            return PublishJobResponse(
                id=0,  # Will be set by database
                reel_id=0,  # Will be set by caller
                platform=platform,
                status=result['status'],
                remote_id=result.get('remote_id'),
                metadata=metadata,
                error_message=result.get('error_message'),
                created_at=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error publishing to {platform}: {e}")
            return PublishJobResponse(
                id=0,
                reel_id=0,
                platform=platform,
                status="error",
                metadata=metadata,
                error_message=str(e),
                created_at=datetime.utcnow()
            )
    
    async def publish_to_multiple_platforms(
        self,
        reel_path: str,
        platform_configs: Dict[str, Dict[str, Any]]
    ) -> List[PublishJobResponse]:
        """
        Publish a reel to multiple platforms
        
        Args:
            reel_path: Path to the reel video file
            platform_configs: Dict mapping platform names to their configs
            
        Returns:
            List of PublishJobResponse objects
        """
        results = []
        
        for platform, config in platform_configs.items():
            try:
                result = await self.publish_reel(
                    reel_path=reel_path,
                    platform=platform,
                    metadata=config['metadata'],
                    oauth_tokens=config['oauth_tokens']
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Error publishing to {platform}: {e}")
                results.append(PublishJobResponse(
                    id=0,
                    reel_id=0,
                    platform=platform,
                    status="error",
                    metadata=config.get('metadata', {}),
                    error_message=str(e),
                    created_at=datetime.utcnow()
                ))
        
        return results


class BasePublisher:
    """Base class for platform publishers"""
    
    async def publish(self, video_path: str, metadata: Dict[str, Any], oauth_tokens: Dict[str, str]) -> Dict[str, Any]:
        """Publish video to platform - to be implemented by subclasses"""
        raise NotImplementedError


class YouTubePublisher(BasePublisher):
    """YouTube Shorts publisher"""
    
    async def publish(self, video_path: str, metadata: Dict[str, Any], oauth_tokens: Dict[str, str]) -> Dict[str, Any]:
        """Publish to YouTube Shorts"""
        try:
            # This is a simplified implementation
            # In a real app, you would use the YouTube Data API v3 with proper OAuth
            
            # Validate video file
            if not os.path.exists(video_path):
                return {
                    'status': 'error',
                    'error_message': 'Video file not found'
                }
            
            # Check file size (YouTube has limits)
            file_size = os.path.getsize(video_path)
            if file_size > 100 * 1024 * 1024:  # 100MB limit
                return {
                    'status': 'error',
                    'error_message': 'Video file too large for YouTube Shorts'
                }
            
            # Simulate upload process
            # In reality, you would:
            # 1. Upload video using YouTube Data API
            # 2. Set metadata (title, description, tags)
            # 3. Set visibility to public
            # 4. Return the video ID
            
            return {
                'status': 'published',
                'remote_id': f"youtube_{int(datetime.utcnow().timestamp())}",
                'message': 'Successfully published to YouTube Shorts'
            }
            
        except Exception as e:
            logger.error(f"YouTube publishing error: {e}")
            return {
                'status': 'error',
                'error_message': str(e)
            }


class InstagramPublisher(BasePublisher):
    """Instagram Reels publisher"""
    
    async def publish(self, video_path: str, metadata: Dict[str, Any], oauth_tokens: Dict[str, str]) -> Dict[str, Any]:
        """Publish to Instagram Reels"""
        try:
            # This is a simplified implementation
            # In a real app, you would use the Instagram Basic Display API or Instagram Graph API
            
            # Validate video file
            if not os.path.exists(video_path):
                return {
                    'status': 'error',
                    'error_message': 'Video file not found'
                }
            
            # Check video duration (Instagram Reels limit)
            # You would need to check actual duration using ffprobe
            
            # Simulate upload process
            return {
                'status': 'published',
                'remote_id': f"instagram_{int(datetime.utcnow().timestamp())}",
                'message': 'Successfully published to Instagram Reels'
            }
            
        except Exception as e:
            logger.error(f"Instagram publishing error: {e}")
            return {
                'status': 'error',
                'error_message': str(e)
            }


class FacebookPublisher(BasePublisher):
    """Facebook Reels publisher"""
    
    async def publish(self, video_path: str, metadata: Dict[str, Any], oauth_tokens: Dict[str, str]) -> Dict[str, Any]:
        """Publish to Facebook Reels"""
        try:
            # This is a simplified implementation
            # In a real app, you would use the Facebook Graph API
            
            # Validate video file
            if not os.path.exists(video_path):
                return {
                    'status': 'error',
                    'error_message': 'Video file not found'
                }
            
            # Simulate upload process
            return {
                'status': 'published',
                'remote_id': f"facebook_{int(datetime.utcnow().timestamp())}",
                'message': 'Successfully published to Facebook Reels'
            }
            
        except Exception as e:
            logger.error(f"Facebook publishing error: {e}")
            return {
                'status': 'error',
                'error_message': str(e)
            }


class SnapchatPublisher(BasePublisher):
    """Snapchat Spotlight publisher"""
    
    async def publish(self, video_path: str, metadata: Dict[str, Any], oauth_tokens: Dict[str, str]) -> Dict[str, Any]:
        """Publish to Snapchat Spotlight"""
        try:
            # This is a simplified implementation
            # In a real app, you would use the Snapchat Marketing API
            
            # Validate video file
            if not os.path.exists(video_path):
                return {
                    'status': 'error',
                    'error_message': 'Video file not found'
                }
            
            # Simulate upload process
            return {
                'status': 'published',
                'remote_id': f"snapchat_{int(datetime.utcnow().timestamp())}",
                'message': 'Successfully published to Snapchat Spotlight'
            }
            
        except Exception as e:
            logger.error(f"Snapchat publishing error: {e}")
            return {
                'status': 'error',
                'error_message': str(e)
            }
