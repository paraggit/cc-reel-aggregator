"""
Main FastAPI application
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from .auth import router as auth_router
from .search import router as search_router
from .reels import router as reels_router
from .publish import router as publish_router

# Create FastAPI app
app = FastAPI(
    title="CC Reel Aggregator",
    description="Find and repurpose Creative Commons YouTube videos into social media reels",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(search_router, prefix="/api/search", tags=["Search"])
app.include_router(reels_router, prefix="/api/reels", tags=["Reels"])
app.include_router(publish_router, prefix="/api/publish", tags=["Publishing"])

# Security scheme
security = HTTPBearer()

@app.get("/")
async def root() -> dict:
    """Root endpoint"""
    return {
        "message": "CC Reel Aggregator API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
