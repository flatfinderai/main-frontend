"""
User Profile management API endpoints for FlatFinder
"""

from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, UserProfile, UserProfileCreate, UserProfileUpdate, UserProfileResponse
from ..auth import get_current_active_user

router = APIRouter(prefix="/profiles", tags=["user-profiles"])


class ProfileService:
    """Service class for user profile operations"""
    
    @staticmethod
    def calculate_budget_from_income(monthly_income: int) -> tuple[int, int]:
        """Calculate recommended budget range from monthly income (30% rule)"""
        max_budget = int(monthly_income * 0.33)  # 33% of income
        min_budget = int(max_budget * 0.7)  # 70% of max budget
        return min_budget, max_budget
    
    @staticmethod
    def create_or_update_profile(
        db: Session,
        user: User,
        profile_data: UserProfileCreate
    ) -> UserProfile:
        """Create or update user profile"""
        
        # Check if profile already exists
        existing_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        
        # Calculate budget if income is provided but budgets aren't
        budget_min = profile_data.budget_min
        budget_max = profile_data.budget_max
        
        if profile_data.monthly_income and (not budget_min or not budget_max):
            calculated_min, calculated_max = ProfileService.calculate_budget_from_income(
                profile_data.monthly_income
            )
            budget_min = budget_min or calculated_min
            budget_max = budget_max or calculated_max
        
        profile_dict = profile_data.model_dump(exclude_unset=True)
        profile_dict.update({
            "budget_min": budget_min,
            "budget_max": budget_max,
            "user_id": user.id
        })
        
        if existing_profile:
            # Update existing profile
            for field, value in profile_dict.items():
                if field != "user_id":  # Don't update user_id
                    setattr(existing_profile, field, value)
            
            db.commit()
            db.refresh(existing_profile)
            return existing_profile
        else:
            # Create new profile
            profile = UserProfile(**profile_dict)
            db.add(profile)
            db.commit()
            db.refresh(profile)
            return profile


@router.post("/", response_model=UserProfileResponse)
def create_profile(
    profile_data: UserProfileCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Create or update user's dream flat profile"""
    try:
        profile = ProfileService.create_or_update_profile(
            db=db,
            user=current_user,
            profile_data=profile_data
        )
        return profile
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create/update profile"
        )


@router.get("/", response_model=Optional[UserProfileResponse])
def get_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Get user's current profile"""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    return profile


@router.put("/", response_model=UserProfileResponse)
def update_profile(
    profile_updates: UserProfileUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Update specific fields in user's profile"""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    # Update only provided fields
    update_data = profile_updates.model_dump(exclude_unset=True)
    
    # Recalculate budget if income is updated
    if "monthly_income" in update_data and update_data["monthly_income"]:
        if "budget_min" not in update_data and "budget_max" not in update_data:
            min_budget, max_budget = ProfileService.calculate_budget_from_income(
                update_data["monthly_income"]
            )
            update_data["budget_min"] = min_budget
            update_data["budget_max"] = max_budget
    
    for field, value in update_data.items():
        setattr(profile, field, value)
    
    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/")
def delete_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """Delete user's profile"""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    db.delete(profile)
    db.commit()
    
    return {"message": "Profile deleted successfully"}