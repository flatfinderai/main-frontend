"""
Outreach management API endpoints
"""

from typing import List, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, OutreachActivity, OutreachActivityResponse, Listing
from ..auth import get_current_active_user
from ..outreach.outreach_service import OutreachService

router = APIRouter(prefix="/outreach", tags=["outreach"])


@router.post("/send")
def send_outreach(
    listing_id: UUID = Body(..., description="Listing ID to contact"),
    personalized_message: str = Body(None, description="Optional personalized message"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send outreach email to a listing"""
    
    # Get the listing
    listing = db.query(Listing).filter(Listing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    # Check if it's a scam
    if listing.is_scam:
        raise HTTPException(status_code=400, detail="Cannot contact listings marked as scams")
    
    # Initialize outreach service
    outreach_service = OutreachService()
    
    # Check rate limits
    rate_limit_check = outreach_service.check_rate_limits(db, current_user)
    if not rate_limit_check["can_send"]:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={
                "X-RateLimit-Limit-Hour": str(rate_limit_check["hour_limit"]),
                "X-RateLimit-Remaining-Hour": str(rate_limit_check["hour_limit"] - rate_limit_check["emails_sent_hour"]),
                "X-RateLimit-Limit-Day": str(rate_limit_check["day_limit"]),
                "X-RateLimit-Remaining-Day": str(rate_limit_check["day_limit"] - rate_limit_check["emails_sent_day"])
            }
        )
    
    # Send outreach
    result = outreach_service.send_initial_inquiry(
        db=db,
        user=current_user,
        listing=listing,
        personalized_message=personalized_message
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/bulk-send")
def bulk_send_outreach(
    listing_ids: List[UUID] = Body(..., description="List of listing IDs to contact"),
    personalized_message: str = Body(None, description="Optional personalized message"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send outreach to multiple listings"""
    
    if len(listing_ids) > 10:
        raise HTTPException(status_code=400, detail="Cannot send to more than 10 listings at once")
    
    # Initialize outreach service
    outreach_service = OutreachService()
    
    # Send bulk outreach
    result = outreach_service.bulk_outreach(
        db=db,
        user=current_user,
        listing_ids=[str(lid) for lid in listing_ids],
        personalized_message=personalized_message
    )
    
    return result


@router.get("/history", response_model=List[dict])
def get_outreach_history(
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's outreach history"""
    
    outreach_service = OutreachService()
    history = outreach_service.get_outreach_history(db, current_user, limit)
    
    return history


@router.get("/rate-limits")
def get_rate_limits(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current rate limit status"""
    
    outreach_service = OutreachService()
    rate_limits = outreach_service.check_rate_limits(db, current_user)
    
    return rate_limits


@router.get("/stats")
def get_outreach_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's outreach statistics"""
    
    # Total emails sent
    total_sent = db.query(OutreachActivity).filter(
        OutreachActivity.user_id == current_user.id,
        OutreachActivity.activity_type == "email_sent",
        OutreachActivity.status == "sent"
    ).count()
    
    # Responses received
    responses_received = db.query(OutreachActivity).filter(
        OutreachActivity.user_id == current_user.id,
        OutreachActivity.activity_type == "email_sent",
        OutreachActivity.response_received_at.isnot(None)
    ).count()
    
    # Calculate response rate
    response_rate = (responses_received / total_sent * 100) if total_sent > 0 else 0
    
    return {
        "total_emails_sent": total_sent,
        "responses_received": responses_received,
        "response_rate_percentage": round(response_rate, 1),
        "pending_responses": total_sent - responses_received
    }