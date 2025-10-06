#!/usr/bin/env python3
"""
CC Reel Aggregator - Main entry point
"""

import uvicorn
from src.cc_reel_aggregator.api.main import app

if __name__ == "__main__":
    uvicorn.run(
        "src.cc_reel_aggregator.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
