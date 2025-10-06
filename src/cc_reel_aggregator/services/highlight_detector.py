"""
Highlight detection service using audio energy and scene change detection
"""

import logging
import numpy as np
import cv2
import librosa
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from ..models.project import Segment, SegmentResponse
from ..core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class HighlightCandidate:
    """Represents a potential highlight segment"""
    start_time: float
    end_time: float
    score: float
    reason: str
    confidence: float


class HighlightDetector:
    """Service for detecting highlights in videos using multiple techniques"""
    
    def __init__(self):
        self.audio_sample_rate = 22050
        self.frame_duration = 1.0  # 1 second frames for analysis
        self.min_segment_duration = 3.0  # Minimum 3 seconds
        self.max_segment_duration = 15.0  # Maximum 15 seconds
    
    def detect_highlights(
        self,
        video_path: str,
        target_duration: int = 30,
        max_segments: int = 5
    ) -> List[SegmentResponse]:
        """
        Detect highlights in a video using multiple techniques
        
        Args:
            video_path: Path to the video file
            target_duration: Target total duration in seconds
            max_segments: Maximum number of segments to return
            
        Returns:
            List of SegmentResponse objects with detected highlights
        """
        try:
            # Extract audio features
            audio_features = self._extract_audio_features(video_path)
            
            # Extract visual features
            visual_features = self._extract_visual_features(video_path)
            
            # Detect audio-based highlights
            audio_highlights = self._detect_audio_highlights(audio_features)
            
            # Detect visual-based highlights
            visual_highlights = self._detect_visual_highlights(visual_features)
            
            # Combine and rank highlights
            all_highlights = audio_highlights + visual_highlights
            ranked_highlights = self._rank_highlights(all_highlights)
            
            # Select segments to meet target duration
            selected_segments = self._select_segments(
                ranked_highlights, target_duration, max_segments
            )
            
            # Convert to SegmentResponse objects
            segments = []
            for i, highlight in enumerate(selected_segments):
                segment = SegmentResponse(
                    id=i + 1,  # Temporary ID
                    source_id="",  # Will be set by caller
                    start_seconds=highlight.start_time,
                    end_seconds=highlight.end_time,
                    score=highlight.score,
                    reason=highlight.reason
                )
                segments.append(segment)
            
            return segments
            
        except Exception as e:
            logger.error(f"Error detecting highlights: {e}")
            return []
    
    def _extract_audio_features(self, video_path: str) -> Dict[str, np.ndarray]:
        """Extract audio features from video"""
        try:
            # Load audio
            y, sr = librosa.load(video_path, sr=self.audio_sample_rate)
            
            # Calculate RMS energy
            frame_length = int(sr * self.frame_duration)
            hop_length = frame_length // 2
            rms = librosa.feature.rms(y=y, frame_length=frame_length, hop_length=hop_length)[0]
            
            # Calculate spectral centroid
            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=hop_length)[0]
            
            # Calculate zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(y, frame_length=frame_length, hop_length=hop_length)[0]
            
            # Calculate tempo
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop_length)
            
            # Calculate onset strength
            onset_frames = librosa.onset.onset_detect(y=y, sr=sr, hop_length=hop_length)
            onset_strength = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)
            
            return {
                'rms': rms,
                'spectral_centroid': spectral_centroid,
                'zcr': zcr,
                'tempo': tempo,
                'beats': beats,
                'onset_frames': onset_frames,
                'onset_strength': onset_strength,
                'sample_rate': sr,
                'hop_length': hop_length
            }
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            return {}
    
    def _extract_visual_features(self, video_path: str) -> Dict[str, Any]:
        """Extract visual features from video"""
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            frame_indices = []
            histograms = []
            motion_scores = []
            
            prev_frame = None
            frame_count = 0
            
            # Sample frames at regular intervals
            sample_interval = max(1, int(fps * self.frame_duration))
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sample_interval == 0:
                    # Convert to grayscale
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    
                    # Calculate histogram
                    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
                    histograms.append(hist.flatten())
                    
                    # Calculate motion score
                    if prev_frame is not None:
                        diff = cv2.absdiff(gray, prev_frame)
                        motion_score = np.mean(diff)
                        motion_scores.append(motion_score)
                    else:
                        motion_scores.append(0)
                    
                    frame_indices.append(frame_count)
                
                prev_frame = gray if frame_count % sample_interval == 0 else prev_frame
                frame_count += 1
            
            cap.release()
            
            return {
                'fps': fps,
                'total_frames': total_frames,
                'frame_indices': frame_indices,
                'histograms': histograms,
                'motion_scores': motion_scores
            }
            
        except Exception as e:
            logger.error(f"Error extracting visual features: {e}")
            return {}
    
    def _detect_audio_highlights(self, audio_features: Dict[str, np.ndarray]) -> List[HighlightCandidate]:
        """Detect highlights based on audio features"""
        highlights = []
        
        if not audio_features:
            return highlights
        
        rms = audio_features.get('rms', np.array([]))
        onset_strength = audio_features.get('onset_strength', np.array([]))
        hop_length = audio_features.get('hop_length', 1)
        sample_rate = audio_features.get('sample_rate', 22050)
        
        if len(rms) == 0:
            return highlights
        
        # Normalize RMS energy
        rms_normalized = (rms - np.min(rms)) / (np.max(rms) - np.min(rms) + 1e-8)
        
        # Find energy peaks
        energy_threshold = np.percentile(rms_normalized, 75)
        energy_peaks = self._find_peaks(rms_normalized, threshold=energy_threshold)
        
        # Find onset peaks
        if len(onset_strength) > 0:
            onset_threshold = np.percentile(onset_strength, 80)
            onset_peaks = self._find_peaks(onset_strength, threshold=onset_threshold)
        else:
            onset_peaks = []
        
        # Convert frame indices to time
        time_per_frame = hop_length / sample_rate
        
        # Create highlights from energy peaks
        for peak_idx in energy_peaks:
            start_time = peak_idx * time_per_frame
            end_time = min(start_time + self.max_segment_duration, 
                          len(rms) * time_per_frame)
            
            # Ensure minimum duration
            if end_time - start_time >= self.min_segment_duration:
                score = rms_normalized[peak_idx]
                highlight = HighlightCandidate(
                    start_time=start_time,
                    end_time=end_time,
                    score=float(score),
                    reason="audio_energy_peak",
                    confidence=float(score)
                )
                highlights.append(highlight)
        
        # Create highlights from onset peaks
        for peak_idx in onset_peaks:
            start_time = peak_idx * time_per_frame
            end_time = min(start_time + self.max_segment_duration,
                          len(onset_strength) * time_per_frame)
            
            if end_time - start_time >= self.min_segment_duration:
                score = onset_strength[peak_idx] / (np.max(onset_strength) + 1e-8)
                highlight = HighlightCandidate(
                    start_time=start_time,
                    end_time=end_time,
                    score=float(score),
                    reason="audio_onset_peak",
                    confidence=float(score)
                )
                highlights.append(highlight)
        
        return highlights
    
    def _detect_visual_highlights(self, visual_features: Dict[str, Any]) -> List[HighlightCandidate]:
        """Detect highlights based on visual features"""
        highlights = []
        
        if not visual_features:
            return highlights
        
        histograms = visual_features.get('histograms', [])
        motion_scores = visual_features.get('motion_scores', [])
        frame_indices = visual_features.get('frame_indices', [])
        fps = visual_features.get('fps', 30)
        
        if len(histograms) < 2:
            return highlights
        
        # Calculate histogram differences (scene changes)
        hist_diffs = []
        for i in range(1, len(histograms)):
            diff = cv2.compareHist(histograms[i-1], histograms[i], cv2.HISTCMP_CORREL)
            hist_diffs.append(1 - diff)  # Convert to difference score
        
        # Find scene change peaks
        if hist_diffs:
            scene_threshold = np.percentile(hist_diffs, 85)
            scene_peaks = self._find_peaks(np.array(hist_diffs), threshold=scene_threshold)
            
            # Create highlights from scene changes
            for peak_idx in scene_peaks:
                if peak_idx < len(frame_indices):
                    start_frame = frame_indices[peak_idx]
                    start_time = start_frame / fps
                    end_time = min(start_time + self.max_segment_duration,
                                  len(frame_indices) * self.frame_duration)
                    
                    if end_time - start_time >= self.min_segment_duration:
                        score = hist_diffs[peak_idx]
                        highlight = HighlightCandidate(
                            start_time=start_time,
                            end_time=end_time,
                            score=float(score),
                            reason="scene_change",
                            confidence=float(score)
                        )
                        highlights.append(highlight)
        
        # Find motion peaks
        if motion_scores:
            motion_threshold = np.percentile(motion_scores, 80)
            motion_peaks = self._find_peaks(np.array(motion_scores), threshold=motion_threshold)
            
            # Create highlights from motion peaks
            for peak_idx in motion_peaks:
                if peak_idx < len(frame_indices):
                    start_frame = frame_indices[peak_idx]
                    start_time = start_frame / fps
                    end_time = min(start_time + self.max_segment_duration,
                                  len(frame_indices) * self.frame_duration)
                    
                    if end_time - start_time >= self.min_segment_duration:
                        score = motion_scores[peak_idx] / (np.max(motion_scores) + 1e-8)
                        highlight = HighlightCandidate(
                            start_time=start_time,
                            end_time=end_time,
                            score=float(score),
                            reason="motion_peak",
                            confidence=float(score)
                        )
                        highlights.append(highlight)
        
        return highlights
    
    def _find_peaks(self, signal: np.ndarray, threshold: float) -> List[int]:
        """Find peaks in a signal above threshold"""
        from scipy.signal import find_peaks
        
        peaks, _ = find_peaks(signal, height=threshold, distance=10)
        return peaks.tolist()
    
    def _rank_highlights(self, highlights: List[HighlightCandidate]) -> List[HighlightCandidate]:
        """Rank highlights by score and remove overlaps"""
        # Sort by score (descending)
        highlights.sort(key=lambda x: x.score, reverse=True)
        
        # Remove overlapping segments
        filtered_highlights = []
        for highlight in highlights:
            is_overlapping = False
            for existing in filtered_highlights:
                if self._segments_overlap(highlight, existing):
                    is_overlapping = True
                    break
            
            if not is_overlapping:
                filtered_highlights.append(highlight)
        
        return filtered_highlights
    
    def _segments_overlap(self, seg1: HighlightCandidate, seg2: HighlightCandidate) -> bool:
        """Check if two segments overlap"""
        return not (seg1.end_time <= seg2.start_time or seg2.end_time <= seg1.start_time)
    
    def _select_segments(
        self, 
        highlights: List[HighlightCandidate], 
        target_duration: int, 
        max_segments: int
    ) -> List[HighlightCandidate]:
        """Select segments to meet target duration"""
        selected = []
        total_duration = 0
        
        for highlight in highlights:
            if len(selected) >= max_segments:
                break
            
            segment_duration = highlight.end_time - highlight.start_time
            if total_duration + segment_duration <= target_duration:
                selected.append(highlight)
                total_duration += segment_duration
        
        return selected
