"""
FlatFinder FastAPI Application
Main application entry point for the FlatFinder MVP
"""

from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import os
from contextlib import asynccontextmanager

from .database import create_database
from .routers import auth, profiles, listings, matches, outreach, homeownership
from .ai.scam_detection import ScamDetectionService
from .ai.matching_engine import MatchingEngine
from .scrapers.scraper_service import ScheduledScrapingService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("flatfinder")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting FlatFinder application...")
    
    # Create database tables
    create_database()
    logger.info("Database tables created")
    
    # Initialize services
    app.state.scam_detection = ScamDetectionService()
    app.state.matching_engine = MatchingEngine()
    app.state.scraper_service = ScheduledScrapingService()
    
    # Start background scraping if enabled
    scraping_enabled = os.getenv("ENABLE_SCRAPING", "false").lower() == "true"
    if scraping_enabled:
        cities = os.getenv("SCRAPING_CITIES", "new york,san francisco").split(",")
        cities = [city.strip() for city in cities]
        
        # Note: In production, this would run in a separate process/container
        logger.info(f"Background scraping enabled for cities: {cities}")
        # asyncio.create_task(app.state.scraper_service.run_scheduled_scraping(cities))
    
    logger.info("FlatFinder application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down FlatFinder application...")


# Create FastAPI app
app = FastAPI(
    title="FlatFinder API",
    description="AI-powered apartment hunting platform",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(profiles.router)
app.include_router(listings.router)
app.include_router(matches.router)
app.include_router(outreach.router)
app.include_router(homeownership.router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to FlatFinder API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": "2025-01-01T00:00:00Z"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )