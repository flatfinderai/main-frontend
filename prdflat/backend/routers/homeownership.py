"""
Homeownership calculation API endpoints for FlatFinder
"""

from typing import Any, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from ..database import get_db
from ..models import User, UserProfile, Listing
from ..auth import get_current_active_user
from ..financial.homeownership_calculator_final import calculate_homeownership_timeline

router = APIRouter(prefix="/homeownership", tags=["homeownership"])


class HomeownershipCalculationRequest(BaseModel):
    """Request model for homeownership timeline calculation"""
    monthly_income: float = Field(..., gt=0, description="Monthly post-tax income")
    actual_rent: float = Field(..., ge=0, description="Monthly rent amount")
    target_property_value: float = Field(..., gt=0, description="Target home purchase price")
    down_payment_percentage: float = Field(0.20, gt=0, le=1, description="Down payment percentage (default 20%)")
    initial_savings: float = Field(0, ge=0, description="Current savings amount")
    savings_annual_return: float = Field(0.05, ge=0, description="Expected annual return on savings")


class HomeownershipCalculationResponse(BaseModel):
    """Response model for homeownership timeline calculation"""
    time_in_years: float = Field(..., description="Years to save for down payment")
    total_down_payment_needed: float = Field(..., description="Total down payment amount required")
    monthly_surplus_savings: float = Field(..., description="Monthly surplus from rent choice")
    target_rent: float = Field(..., description="Recommended rent (1/3 of income)")


class ListingHomeownershipAnalysis(BaseModel):
    """Analysis of how a specific listing affects homeownership timeline"""
    listing_id: UUID
    listing_title: str
    listing_price: int
    homeownership_timeline: HomeownershipCalculationResponse


@router.post("/calculate", response_model=HomeownershipCalculationResponse)
def calculate_timeline(
    calculation_request: HomeownershipCalculationRequest,
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """Calculate homeownership timeline based on income and rent choice"""
    
    try:
        result = calculate_homeownership_timeline(
            monthly_income=calculation_request.monthly_income,
            actual_rent=calculation_request.actual_rent,
            target_property_value=calculation_request.target_property_value,
            down_payment_percentage=calculation_request.down_payment_percentage,
            initial_savings=calculation_request.initial_savings,
            savings_annual_return=calculation_request.savings_annual_return
        )
        
        return HomeownershipCalculationResponse(**result)
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/profile-analysis", response_model=HomeownershipCalculationResponse)
def analyze_user_profile(
    target_property_value: float = Query(..., gt=0, description="Target home purchase price"),
    actual_rent: Optional[float] = Query(None, description="Override rent amount"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Analyze homeownership timeline using user's profile information"""
    
    # Get user profile
    user_profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found. Please create a profile first.")
    
    if not user_profile.monthly_income:
        raise HTTPException(status_code=400, detail="Monthly income is required in your profile for homeownership analysis.")
    
    # Use actual rent from query parameter or estimate from budget
    rent_amount = actual_rent
    if rent_amount is None:
        if user_profile.budget_max:
            rent_amount = user_profile.budget_max
        else:
            # Use target rent as fallback
            rent_amount = user_profile.monthly_income / 3
    
    try:
        result = calculate_homeownership_timeline(
            monthly_income=user_profile.monthly_income,
            actual_rent=rent_amount,
            target_property_value=target_property_value
        )
        
        return HomeownershipCalculationResponse(**result)
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/listing-analysis/{listing_id}", response_model=ListingHomeownershipAnalysis)
def analyze_listing_impact(
    listing_id: UUID,
    target_property_value: float = Query(..., gt=0, description="Target home purchase price"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Analyze how a specific listing affects homeownership timeline"""
    
    # Get user profile
    user_profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found. Please create a profile first.")
    
    if not user_profile.monthly_income:
        raise HTTPException(status_code=400, detail="Monthly income is required in your profile for homeownership analysis.")
    
    # Get listing
    listing = db.query(Listing).filter(Listing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    try:
        result = calculate_homeownership_timeline(
            monthly_income=user_profile.monthly_income,
            actual_rent=listing.price,
            target_property_value=target_property_value
        )
        
        return ListingHomeownershipAnalysis(
            listing_id=listing.id,
            listing_title=listing.title,
            listing_price=listing.price,
            homeownership_timeline=HomeownershipCalculationResponse(**result)
        )
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compare-listings", response_model=List[ListingHomeownershipAnalysis])
def compare_listings_homeownership_impact(
    listing_ids: List[UUID],
    target_property_value: float = Query(..., gt=0, description="Target home purchase price"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Compare how multiple listings affect homeownership timeline"""
    
    if len(listing_ids) > 10:
        raise HTTPException(status_code=400, detail="Cannot compare more than 10 listings at once")
    
    # Get user profile
    user_profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found. Please create a profile first.")
    
    if not user_profile.monthly_income:
        raise HTTPException(status_code=400, detail="Monthly income is required in your profile for homeownership analysis.")
    
    results = []
    
    for listing_id in listing_ids:
        # Get listing
        listing = db.query(Listing).filter(Listing.id == listing_id).first()
        if not listing:
            continue  # Skip missing listings
        
        try:
            timeline_result = calculate_homeownership_timeline(
                monthly_income=user_profile.monthly_income,
                actual_rent=listing.price,
                target_property_value=target_property_value
            )
            
            results.append(ListingHomeownershipAnalysis(
                listing_id=listing.id,
                listing_title=listing.title,
                listing_price=listing.price,
                homeownership_timeline=HomeownershipCalculationResponse(**timeline_result)
            ))
        
        except Exception:
            continue  # Skip listings that cause calculation errors
    
    # Sort by homeownership timeline (shortest first)
    results.sort(key=lambda x: x.homeownership_timeline.time_in_years)
    
    return results


@router.get("/rent-optimization")
def get_rent_optimization_suggestions(
    target_property_value: float = Query(..., gt=0, description="Target home purchase price"),
    desired_timeline_years: float = Query(..., gt=0, description="Desired timeline in years"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Get rent optimization suggestions to achieve desired homeownership timeline"""
    
    # Get user profile
    user_profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="User profile not found. Please create a profile first.")
    
    if not user_profile.monthly_income:
        raise HTTPException(status_code=400, detail="Monthly income is required in your profile for homeownership analysis.")
    
    target_rent = user_profile.monthly_income / 3
    
    # Test different rent amounts to find what achieves the desired timeline
    rent_options = []
    for rent_multiplier in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]:
        test_rent = target_rent * rent_multiplier
        
        try:
            result = calculate_homeownership_timeline(
                monthly_income=user_profile.monthly_income,
                actual_rent=test_rent,
                target_property_value=target_property_value
            )
            
            rent_options.append({
                "rent_amount": round(test_rent, 2),
                "timeline_years": result["time_in_years"],
                "monthly_surplus": result["monthly_surplus_savings"],
                "difference_from_target": abs(result["time_in_years"] - desired_timeline_years)
            })
        
        except Exception:
            continue
    
    # Sort by how close to desired timeline
    rent_options.sort(key=lambda x: x["difference_from_target"])
    
    return {
        "target_timeline_years": desired_timeline_years,
        "target_property_value": target_property_value,
        "recommended_rent_options": rent_options[:5],  # Top 5 closest options
        "current_target_rent": round(target_rent, 2)
    }