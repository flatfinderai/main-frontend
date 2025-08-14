"""
Listing management API endpoints
"""

from typing import List, Optional, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from ..database import get_db
from ..models import Listing, ListingResponse, User
from ..auth import get_current_active_user
from ..ai.scam_detection import ScamDetectionService
from ..scrapers.scraper_service import run_scraping

router = APIRouter(prefix="/listings", tags=["listings"])


@router.get("/", response_model=List[ListingResponse])
def get_listings(
    city: Optional[str] = Query(None, description="Filter by city"),
    neighborhood: Optional[str] = Query(None, description="Filter by neighborhood"),
    min_price: Optional[int] = Query(None, description="Minimum price filter"),
    max_price: Optional[int] = Query(None, description="Maximum price filter"),
    bedrooms: Optional[int] = Query(None, description="Number of bedrooms"),
    exclude_scams: bool = Query(True, description="Exclude detected scams"),
    limit: int = Query(50, le=100, description="Number of listings to return"),
    offset: int = Query(0, description="Number of listings to skip"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get listings with filtering and pagination"""
    
    query = db.query(Listing)
    
    # Apply filters
    if city:
        query = query.filter(Listing.city.ilike(f"%{city}%"))
    
    if neighborhood:
        query = query.filter(Listing.neighborhood.ilike(f"%{neighborhood}%"))
    
    if min_price is not None:
        query = query.filter(Listing.price >= min_price)
    
    if max_price is not None:
        query = query.filter(Listing.price <= max_price)
    
    if bedrooms is not None:
        query = query.filter(Listing.bedrooms == bedrooms)
    
    if exclude_scams:
        query = query.filter(Listing.is_scam == False)
    
    # Order by most recent first, then by gem score
    query = query.order_by(desc(Listing.gem_score), desc(Listing.created_at))
    
    # Apply pagination
    listings = query.offset(offset).limit(limit).all()
    
    return listings


@router.get("/{listing_id}", response_model=ListingResponse)
def get_listing(
    listing_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific listing by ID"""
    
    listing = db.query(Listing).filter(Listing.id == listing_id).first()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    return listing


@router.post("/trigger-scraping")
def trigger_scraping(
    background_tasks: BackgroundTasks,
    cities: List[str] = Query(..., description="Cities to scrape"),
    sources: Optional[List[str]] = Query(None, description="Sources to scrape from"),
    max_pages: int = Query(3, description="Maximum pages to scrape"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Trigger manual scraping (admin only in production)"""
    
    # In production, this would check for admin role
    # For now, any authenticated user can trigger
    
    background_tasks.add_task(
        run_scraping,
        cities=cities,
        sources=sources,
        max_pages=max_pages
    )
    
    return {
        "message": "Scraping started in background",
        "cities": cities,
        "sources": sources,
        "max_pages": max_pages
    }


@router.post("/analyze-scams")
def analyze_scams(
    background_tasks: BackgroundTasks,
    limit: int = Query(100, description="Number of listings to analyze"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Trigger scam analysis for listings"""
    
    def run_scam_analysis():
        scam_service = ScamDetectionService()
        results = scam_service.batch_analyze_listings(db, limit)
        return results
    
    background_tasks.add_task(run_scam_analysis)
    
    return {
        "message": "Scam analysis started in background",
        "limit": limit
    }