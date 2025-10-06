#!/usr/bin/env python3
"""
Simple test script for CC Reel Aggregator
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test that all modules can be imported"""
    try:
        from cc_reel_aggregator.core.config import settings
        print("✓ Config imported successfully")
        
        from cc_reel_aggregator.models.user import User, UserCreate
        print("✓ User models imported successfully")
        
        from cc_reel_aggregator.models.project import Project, SourceVideo
        print("✓ Project models imported successfully")
        
        from cc_reel_aggregator.services.youtube_service import YouTubeService
        print("✓ YouTube service imported successfully")
        
        from cc_reel_aggregator.services.highlight_detector import HighlightDetector
        print("✓ Highlight detector imported successfully")
        
        from cc_reel_aggregator.services.reel_assembler import ReelAssembler
        print("✓ Reel assembler imported successfully")
        
        from cc_reel_aggregator.services.publisher import Publisher
        print("✓ Publisher imported successfully")
        
        from cc_reel_aggregator.api.main import app
        print("✓ FastAPI app imported successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_fastapi_app():
    """Test that FastAPI app can be created"""
    try:
        from cc_reel_aggregator.api.main import app
        
        # Test that app has the expected routes
        routes = [route.path for route in app.routes]
        expected_routes = ["/", "/health", "/docs", "/redoc"]
        
        for route in expected_routes:
            if route in routes:
                print(f"✓ Route {route} found")
            else:
                print(f"✗ Route {route} not found")
                return False
        
        return True
        
    except Exception as e:
        print(f"✗ FastAPI app error: {e}")
        return False

if __name__ == "__main__":
    print("Testing CC Reel Aggregator...")
    print("=" * 50)
    
    success = True
    
    print("\n1. Testing imports...")
    success &= test_imports()
    
    print("\n2. Testing FastAPI app...")
    success &= test_fastapi_app()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ All tests passed! The application is ready to run.")
        print("\nTo start the application:")
        print("  poetry run python run.py")
        print("  or")
        print("  ./start.sh")
    else:
        print("✗ Some tests failed. Please check the errors above.")
        sys.exit(1)
