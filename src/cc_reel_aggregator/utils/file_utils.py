"""
File utility functions
"""

import logging
import os
import shutil
import tempfile
from typing import Optional
from ..core.config import settings

logger = logging.getLogger(__name__)


def ensure_temp_dir() -> str:
    """
    Ensure temporary directory exists and return its path
    
    Returns:
        Path to temporary directory
    """
    temp_dir = settings.temp_dir
    os.makedirs(temp_dir, exist_ok=True)
    return temp_dir


def cleanup_temp_files(file_paths: list) -> None:
    """
    Clean up temporary files
    
    Args:
        file_paths: List of file paths to clean up
    """
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up temporary file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to clean up file {file_path}: {e}")


def cleanup_temp_dir() -> None:
    """
    Clean up entire temporary directory
    """
    try:
        if os.path.exists(settings.temp_dir):
            shutil.rmtree(settings.temp_dir)
            logger.info("Cleaned up temporary directory")
    except Exception as e:
        logger.warning(f"Failed to clean up temporary directory: {e}")


def get_temp_file_path(prefix: str = "temp", suffix: str = ".mp4") -> str:
    """
    Get a temporary file path
    
    Args:
        prefix: File prefix
        suffix: File suffix
        
    Returns:
        Path to temporary file
    """
    temp_dir = ensure_temp_dir()
    return os.path.join(temp_dir, f"{prefix}_{os.urandom(8).hex()}{suffix}")


def ensure_directory_exists(directory_path: str) -> None:
    """
    Ensure directory exists, create if it doesn't
    
    Args:
        directory_path: Path to directory
    """
    os.makedirs(directory_path, exist_ok=True)
