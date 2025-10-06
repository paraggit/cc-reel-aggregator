"""
YouTube Data API v3 service for searching Creative Commons videos
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from ..core.config import settings
from ..models.project import SourceVideo, SourceVideoResponse

logger = logging.getLogger(__name__)


class YouTubeService:
    """Service for interacting with YouTube Data API v3"""
    
    def __init__(self):
        self.api_key = settings.youtube_api_key
        self.youtube = build('youtube', 'v3', developerKey=self.api_key)
    
    def search_cc_videos(
        self,
        query: str,
        interest_category: Optional[str] = None,
        duration: Optional[str] = None,
        published_after: Optional[datetime] = None,
        region_code: Optional[str] = None,
        language: Optional[str] = None,
        max_results: int = 50
    ) -> List[SourceVideoResponse]:
        """
        Search for Creative Commons videos on YouTube
        
        Args:
            query: Search query string
            interest_category: Category filter (movies, sports, gaming, etc.)
            duration: Duration filter (short, medium, long)
            published_after: Only videos published after this date
            region_code: Region code (e.g., 'IN', 'US')
            language: Language code (e.g., 'en', 'hi')
            max_results: Maximum number of results to return
            
        Returns:
            List of SourceVideoResponse objects
        """
        try:
            # Build search parameters
            search_params = {
                'part': 'snippet',
                'q': query,
                'type': 'video',
                'videoLicense': 'creativeCommon',  # Only Creative Commons videos
                'order': 'viewCount',  # Sort by view count
                'maxResults': min(max_results, 50),  # API limit is 50 per request
                'safeSearch': 'moderate'
            }
            
            # Add optional filters
            if region_code:
                search_params['regionCode'] = region_code
            if language:
                search_params['relevanceLanguage'] = language
            if published_after:
                search_params['publishedAfter'] = published_after.isoformat() + 'Z'
            
            # Add category filter if specified
            if interest_category:
                category_id = self._get_category_id(interest_category)
                if category_id:
                    search_params['videoCategoryId'] = category_id
            
            # Add duration filter
            if duration:
                duration_filter = self._get_duration_filter(duration)
                if duration_filter:
                    search_params['videoDuration'] = duration_filter
            
            # Execute search
            search_response = self.youtube.search().list(**search_params).execute()
            
            # Extract video IDs
            video_ids = [item['id']['videoId'] for item in search_response.get('items', [])]
            
            if not video_ids:
                return []
            
            # Get detailed video information
            videos_response = self.youtube.videos().list(
                part='snippet,statistics,contentDetails',
                id=','.join(video_ids)
            ).execute()
            
            # Convert to SourceVideoResponse objects
            videos = []
            for item in videos_response.get('items', []):
                try:
                    video = self._parse_video_item(item)
                    if video:
                        videos.append(video)
                except Exception as e:
                    logger.error(f"Error parsing video {item.get('id', 'unknown')}: {e}")
                    continue
            
            # Sort by view count (descending)
            videos.sort(key=lambda x: x.views, reverse=True)
            
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            raise Exception(f"YouTube API error: {e}")
        except Exception as e:
            logger.error(f"Error searching YouTube videos: {e}")
            raise
    
    def _get_category_id(self, interest_category: str) -> Optional[str]:
        """Map interest category to YouTube category ID"""
        category_mapping = {
            'movies': '1',      # Film & Animation
            'sports': '17',     # Sports
            'gaming': '20',     # Gaming
            'news': '25',       # News & Politics
            'travel': '19',     # Travel & Events
            'music': '10',      # Music
            'education': '27',  # Education
            'comedy': '23',     # Comedy
            'tech': '28',       # Science & Technology
            'fashion': '26',    # Howto & Style
            'food': '26',       # Howto & Style (food content often here)
            'other': None       # No specific category
        }
        return category_mapping.get(interest_category.lower())
    
    def _get_duration_filter(self, duration: str) -> Optional[str]:
        """Map duration string to YouTube duration filter"""
        duration_mapping = {
            'short': 'short',    # < 4 minutes
            'medium': 'medium',  # 4-20 minutes
            'long': 'long'       # > 20 minutes
        }
        return duration_mapping.get(duration.lower())
    
    def _parse_video_item(self, item: Dict[str, Any]) -> Optional[SourceVideoResponse]:
        """Parse YouTube API video item to SourceVideoResponse"""
        try:
            snippet = item['snippet']
            statistics = item.get('statistics', {})
            content_details = item.get('contentDetails', {})
            
            # Parse duration (ISO 8601 format like PT4M13S)
            duration_str = content_details.get('duration', 'PT0S')
            duration_seconds = self._parse_duration(duration_str)
            
            # Parse published date
            published_at = datetime.fromisoformat(
                snippet['publishedAt'].replace('Z', '+00:00')
            )
            
            # Get view count
            view_count = int(statistics.get('viewCount', 0))
            
            # Build video URL
            video_id = item['id']
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            return SourceVideoResponse(
                id=video_id,
                title=snippet['title'],
                channel=snippet['channelTitle'],
                channel_id=snippet['channelId'],
                description=snippet.get('description', ''),
                license='creativeCommon',
                views=view_count,
                duration_seconds=duration_seconds,
                published_at=published_at,
                thumbnail_url=snippet['thumbnails'].get('high', {}).get('url'),
                video_url=video_url,
                region_code=None,  # Not available in search results
                language=snippet.get('defaultLanguage')
            )
            
        except Exception as e:
            logger.error(f"Error parsing video item: {e}")
            return None
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration string to seconds"""
        import re
        
        # Match PT4M13S format
        pattern = r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?'
        match = re.match(pattern, duration_str)
        
        if not match:
            return 0
        
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        
        return hours * 3600 + minutes * 60 + seconds
    
    def get_video_details(self, video_id: str) -> Optional[SourceVideoResponse]:
        """Get detailed information for a specific video"""
        try:
            response = self.youtube.videos().list(
                part='snippet,statistics,contentDetails',
                id=video_id
            ).execute()
            
            items = response.get('items', [])
            if not items:
                return None
            
            return self._parse_video_item(items[0])
            
        except HttpError as e:
            logger.error(f"YouTube API error getting video {video_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting video details for {video_id}: {e}")
            return None
