"""
Video utility functions
"""

import logging
import os
import subprocess
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


def download_video(video_id: str, output_path: str) -> bool:
    """
    Download video from YouTube using yt-dlp
    
    Args:
        video_id: YouTube video ID
        output_path: Path to save the video
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Check if yt-dlp is available
        try:
            subprocess.run(['yt-dlp', '--version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("yt-dlp not found. Please install yt-dlp to download videos.")
            return False
        
        # Download video
        url = f"https://www.youtube.com/watch?v={video_id}"
        cmd = [
            'yt-dlp',
            '--format', 'best[height<=720]',  # Limit to 720p for processing
            '--output', output_path,
            url
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"Successfully downloaded video {video_id}")
            return True
        else:
            logger.error(f"Failed to download video {video_id}: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Error downloading video {video_id}: {e}")
        return False


def get_video_info(video_path: str) -> Optional[Dict[str, Any]]:
    """
    Get video information using ffprobe
    
    Args:
        video_path: Path to video file
        
    Returns:
        Dictionary with video information or None if failed
    """
    try:
        import ffmpeg
        
        probe = ffmpeg.probe(video_path)
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        
        return {
            'width': int(video_stream['width']),
            'height': int(video_stream['height']),
            'duration': float(video_stream['duration']),
            'fps': eval(video_stream['r_frame_rate']),
            'codec': video_stream['codec_name'],
            'bitrate': int(video_stream.get('bit_rate', 0))
        }
        
    except Exception as e:
        logger.error(f"Error getting video info: {e}")
        return None


def validate_video_file(video_path: str) -> bool:
    """
    Validate that a video file exists and is readable
    
    Args:
        video_path: Path to video file
        
    Returns:
        True if valid, False otherwise
    """
    try:
        if not os.path.exists(video_path):
            return False
        
        # Try to get video info to validate it's readable
        info = get_video_info(video_path)
        return info is not None
        
    except Exception as e:
        logger.error(f"Error validating video file: {e}")
        return False
