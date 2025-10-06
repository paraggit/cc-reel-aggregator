"""
Reel assembly service for creating 9:16 vertical videos with attribution
"""

import logging
import os
import tempfile
import time
from typing import List, Dict, Any, Optional, Tuple
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import ffmpeg
from ..core.config import settings
from ..models.project import Segment, Reel, ReelResponse

logger = logging.getLogger(__name__)


class ReelAssembler:
    """Service for assembling video segments into 9:16 reels"""
    
    def __init__(self):
        self.target_width = 1080
        self.target_height = 1920  # 9:16 aspect ratio
        self.fps = 30
        self.temp_dir = settings.temp_dir
        
        # Ensure temp directory exists
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def assemble_reel(
        self,
        video_path: str,
        segments: List[Segment],
        style: str = "clean",
        captioned: bool = False,
        attribution_info: Dict[str, str] = None
    ) -> str:
        """
        Assemble a reel from video segments
        
        Args:
            video_path: Path to the source video
            segments: List of segments to include
            style: Style template (clean, captioned, blurred_bg)
            captioned: Whether to add captions
            attribution_info: Attribution information for CC license
            
        Returns:
            Path to the assembled reel file
        """
        try:
            # Create temporary files
            with tempfile.TemporaryDirectory(dir=self.temp_dir) as temp_dir:
                # Extract segments
                segment_files = self._extract_segments(video_path, segments, temp_dir)
                
                # Process segments based on style
                processed_segments = self._process_segments(segment_files, style, temp_dir)
                
                # Concatenate segments
                concatenated_path = self._concatenate_segments(processed_segments, temp_dir)
                
                # Add attribution if provided
                if attribution_info:
                    final_path = self._add_attribution(concatenated_path, attribution_info, temp_dir)
                else:
                    final_path = concatenated_path
                
                # Add captions if requested
                if captioned:
                    final_path = self._add_captions(final_path, temp_dir)
                
                # Export final reel
                output_path = os.path.join(self.temp_dir, f"reel_{int(time.time())}.mp4")
                self._export_reel(final_path, output_path)
                
                return output_path
                
        except Exception as e:
            logger.error(f"Error assembling reel: {e}")
            raise
    
    def _extract_segments(
        self, 
        video_path: str, 
        segments: List[Segment], 
        temp_dir: str
    ) -> List[str]:
        """Extract video segments from source video"""
        segment_files = []
        
        for i, segment in enumerate(segments):
            segment_path = os.path.join(temp_dir, f"segment_{i}.mp4")
            
            # Extract segment using ffmpeg
            (
                ffmpeg
                .input(video_path, ss=segment.start_seconds, t=segment.end_seconds - segment.start_seconds)
                .output(segment_path, vcodec='libx264', acodec='aac', r=self.fps)
                .overwrite_output()
                .run(quiet=True)
            )
            
            segment_files.append(segment_path)
        
        return segment_files
    
    def _process_segments(
        self, 
        segment_files: List[str], 
        style: str, 
        temp_dir: str
    ) -> List[str]:
        """Process segments based on style template"""
        processed_files = []
        
        for i, segment_file in enumerate(segment_files):
            processed_path = os.path.join(temp_dir, f"processed_segment_{i}.mp4")
            
            if style == "clean":
                # Simple crop to 9:16
                self._crop_to_9_16(segment_file, processed_path)
            elif style == "blurred_bg":
                # Crop with blurred background
                self._crop_with_blurred_bg(segment_file, processed_path)
            elif style == "captioned":
                # Crop and prepare for captions
                self._crop_to_9_16(segment_file, processed_path)
            else:
                # Default to clean
                self._crop_to_9_16(segment_file, processed_path)
            
            processed_files.append(processed_path)
        
        return processed_files
    
    def _crop_to_9_16(self, input_path: str, output_path: str):
        """Crop video to 9:16 aspect ratio with smart centering"""
        # Get video dimensions
        probe = ffmpeg.probe(input_path)
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        
        # Calculate crop dimensions
        target_ratio = 9 / 16
        current_ratio = width / height
        
        if current_ratio > target_ratio:
            # Video is wider than target, crop width
            new_width = int(height * target_ratio)
            x_offset = (width - new_width) // 2
            crop_params = f"{new_width}:{height}:{x_offset}:0"
        else:
            # Video is taller than target, crop height
            new_height = int(width / target_ratio)
            y_offset = (height - new_height) // 2
            crop_params = f"{width}:{new_height}:0:{y_offset}"
        
        # Scale to target resolution
        (
            ffmpeg
            .input(input_path)
            .filter('crop', crop_params)
            .filter('scale', self.target_width, self.target_height)
            .output(output_path, vcodec='libx264', acodec='aac', r=self.fps)
            .overwrite_output()
            .run(quiet=True)
        )
    
    def _crop_with_blurred_bg(self, input_path: str, output_path: str):
        """Crop video to 9:16 with blurred background"""
        # Get video dimensions
        probe = ffmpeg.probe(input_path)
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        
        # Calculate crop dimensions for center content
        target_ratio = 9 / 16
        current_ratio = width / height
        
        if current_ratio > target_ratio:
            # Video is wider, crop width
            new_width = int(height * target_ratio)
            x_offset = (width - new_width) // 2
            crop_params = f"{new_width}:{height}:{x_offset}:0"
        else:
            # Video is taller, crop height
            new_height = int(width / target_ratio)
            y_offset = (height - new_height) // 2
            crop_params = f"{width}:{new_height}:0:{y_offset}"
        
        # Create blurred background and overlay
        (
            ffmpeg
            .input(input_path)
            .filter('scale', self.target_width, self.target_height)
            .filter('boxblur', 20)
            .output(output_path, vcodec='libx264', acodec='aac', r=self.fps)
            .overwrite_output()
            .run(quiet=True)
        )
    
    def _concatenate_segments(self, segment_files: List[str], temp_dir: str) -> str:
        """Concatenate video segments into single file"""
        if len(segment_files) == 1:
            return segment_files[0]
        
        # Create concat file for ffmpeg
        concat_file = os.path.join(temp_dir, "concat.txt")
        with open(concat_file, 'w') as f:
            for segment_file in segment_files:
                f.write(f"file '{segment_file}'\n")
        
        output_path = os.path.join(temp_dir, "concatenated.mp4")
        
        (
            ffmpeg
            .input(concat_file, format='concat', safe=0)
            .output(output_path, vcodec='copy', acodec='copy')
            .overwrite_output()
            .run(quiet=True)
        )
        
        return output_path
    
    def _add_attribution(
        self, 
        video_path: str, 
        attribution_info: Dict[str, str], 
        temp_dir: str
    ) -> str:
        """Add CC attribution card to video"""
        # Create attribution text
        title = attribution_info.get('title', 'Unknown')
        channel = attribution_info.get('channel', 'Unknown')
        
        attribution_text = f"Clips from: {title}\nby {channel}\nCC-BY 4.0"
        
        # Create attribution image
        attribution_img = self._create_attribution_image(attribution_text)
        attribution_img_path = os.path.join(temp_dir, "attribution.png")
        attribution_img.save(attribution_img_path)
        
        # Add attribution to video (last 3 seconds)
        output_path = os.path.join(temp_dir, "with_attribution.mp4")
        
        # Get video duration
        probe = ffmpeg.probe(video_path)
        duration = float(probe['streams'][0]['duration'])
        
        # Create attribution video (3 seconds)
        attribution_video = os.path.join(temp_dir, "attribution_video.mp4")
        (
            ffmpeg
            .input(attribution_img_path, loop=1, t=3)
            .filter('scale', self.target_width, self.target_height)
            .output(attribution_video, vcodec='libx264', r=self.fps)
            .overwrite_output()
            .run(quiet=True)
        )
        
        # Concatenate main video with attribution
        concat_file = os.path.join(temp_dir, "final_concat.txt")
        with open(concat_file, 'w') as f:
            f.write(f"file '{video_path}'\n")
            f.write(f"file '{attribution_video}'\n")
        
        (
            ffmpeg
            .input(concat_file, format='concat', safe=0)
            .output(output_path, vcodec='libx264', acodec='aac', r=self.fps)
            .overwrite_output()
            .run(quiet=True)
        )
        
        return output_path
    
    def _create_attribution_image(self, text: str) -> Image.Image:
        """Create attribution image with text"""
        # Create image with dark background
        img = Image.new('RGB', (self.target_width, self.target_height), color='black')
        draw = ImageDraw.Draw(img)
        
        # Try to use a system font, fallback to default
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 48)
        except:
            font = ImageFont.load_default()
        
        # Calculate text position (centered)
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (self.target_width - text_width) // 2
        y = (self.target_height - text_height) // 2
        
        # Draw text
        draw.text((x, y), text, fill='white', font=font, align='center')
        
        return img
    
    def _add_captions(self, video_path: str, temp_dir: str) -> str:
        """Add auto-generated captions to video"""
        # This is a placeholder - in a real implementation, you would:
        # 1. Extract audio from video
        # 2. Use speech-to-text service (e.g., Google Speech-to-Text)
        # 3. Generate subtitle file
        # 4. Burn subtitles into video
        
        # For now, just return the input video
        return video_path
    
    def _export_reel(self, input_path: str, output_path: str):
        """Export final reel with platform-optimized settings"""
        (
            ffmpeg
            .input(input_path)
            .output(
                output_path,
                vcodec='libx264',
                acodec='aac',
                r=self.fps,
                preset='fast',
                crf=23,
                maxrate='2M',
                bufsize='4M',
                pix_fmt='yuv420p'
            )
            .overwrite_output()
            .run(quiet=True)
        )
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video information for processing"""
        try:
            probe = ffmpeg.probe(video_path)
            video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
            
            return {
                'width': int(video_stream['width']),
                'height': int(video_stream['height']),
                'duration': float(video_stream['duration']),
                'fps': eval(video_stream['r_frame_rate']),
                'codec': video_stream['codec_name']
            }
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {}
