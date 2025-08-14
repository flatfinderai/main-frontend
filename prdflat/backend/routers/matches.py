"""
User matching API endpoints
"""

from typing import List, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, UserMatch, UserMatchResponse, UserMatchUpdate
from ..auth import get_current_active_user
from ..ai.matching_engine import MatchingEngine

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("/", response_model=List[UserMatchResponse])
def get_my_matches(
    status: str = Query(None, description="Filter by match status"),
    limit: int = Query(50, le=100, description="Number of matches to return"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current user's matches"""
    
    query = db.query(UserMatch).filter(UserMatch.user_id == current_user.id)
    
    if status:
        query = query.filter(UserMatch.user_status == status)
    
    # Order by match score (highest first)
    matches = query.order_by(UserMatch.match_score.desc()).limit(limit).all()
    
    # Include listing data in response
    for match in matches:
        # This will automatically include listing data due to the relationship
        pass
    
    return matches


@router.post("/refresh")
def refresh_matches(
    background_tasks: BackgroundTasks,
    limit: int = Query(50, description="Maximum matches to generate"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Refresh matches for current user"""
    
    def generate_matches():
        matching_engine = MatchingEngine()
        
        # Find new matches
        scored_matches = matching_engine.find_matches_for_user(
            db=db,
            user=current_user,
            limit=limit
        )
        
        # Save matches to database
        saved_count = matching_engine.save_user_matches(
            db=db,
            user=current_user,
            scored_matches=scored_matches
        )
        
        return {
            "matches_found": len(scored_matches),
            "matches_saved": saved_count
        }
    
    background_tasks.add_task(generate_matches)
    
    return {
        "message": "Match refresh started in background",
        "user_id": current_user.id
    }


@router.put("/{match_id}", response_model=UserMatchResponse)
def update_match_status(
    match_id: UUID,
    match_update: UserMatchUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update match status (interested, not_interested, etc.)"""
    
    match = db.query(UserMatch).filter(
        UserMatch.id == match_id,
        UserMatch.user_id == current_user.id
    ).first()
    
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Update match with provided data
    update_data = match_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(match, field, value)
    
    db.commit()
    db.refresh(match)
    
    return match


@router.get("/stats")
def get_match_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's matching statistics"""
    
    total_matches = db.query(UserMatch).filter(UserMatch.user_id == current_user.id).count()
    
    interested_matches = db.query(UserMatch).filter(
        UserMatch.user_id == current_user.id,
        UserMatch.user_status == "interested"
    ).count()
    
    contacted_matches = db.query(UserMatch).filter(
        UserMatch.user_id == current_user.id,
        UserMatch.user_status == "contacted"
    ).count()
    
    # Get average match score
    matches = db.query(UserMatch).filter(UserMatch.user_id == current_user.id).all()
    avg_score = sum(match.match_score for match in matches) / len(matches) if matches else 0
    
    return {
        "total_matches": total_matches,
        "interested_matches": interested_matches,
        "contacted_matches": contacted_matches,
        "average_match_score": round(avg_score, 3),
        "match_rate": round(interested_matches / total_matches * 100, 1) if total_matches > 0 else 0
    }