"""
FlatFinder Database Models
SQLAlchemy models and Pydantic schemas for the FlatFinder application
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from uuid import UUID, uuid4
import uuid

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Date, ForeignKey, Text, Float
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from passlib.context import CryptContext

# SQLAlchemy Base
Base = declarative_base()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ==================== SQLAlchemy ORM Models ====================

class User(Base):
    __tablename__ = "users"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    matches = relationship("UserMatch", back_populates="user", cascade="all, delete-orphan")
    outreach_activities = relationship("OutreachActivity", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Basic preferences from F-01, F-02
    target_city = Column(String(100), nullable=False)
    monthly_income = Column(Integer)
    desired_bedrooms = Column(Integer)
    move_in_date = Column(Date)
    
    # Advanced preferences
    neighborhoods = Column(JSONB, default=list)  # ["manhattan", "brooklyn"]
    must_haves = Column(JSONB, default=list)  # ["pet_friendly", "in_unit_laundry"]
    dealbreakers = Column(JSONB, default=list)  # ["no_smoking", "ground_floor_only"]
    vibe_check_keywords = Column(JSONB, default=list)  # ["natural light", "modern"]
    
    # Commute preferences
    work_address = Column(Text)
    max_commute_minutes = Column(Integer, default=30)
    
    # Budget (calculated from income or manually set)
    budget_min = Column(Integer)
    budget_max = Column(Integer)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="profile")


class Listing(Base):
    __tablename__ = "listings"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Basic listing info
    external_id = Column(String(255), unique=True, index=True)  # ID from source (Craigslist, etc.)
    source = Column(String(50), nullable=False)  # "craigslist", "kijiji"
    url = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    description = Column(Text)
    
    # Property details
    price = Column(Integer, nullable=False)
    bedrooms = Column(Integer)
    bathrooms = Column(Float)
    square_feet = Column(Integer)
    
    # Location
    address = Column(Text)
    neighborhood = Column(String(100))
    city = Column(String(100), nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    
    # Listing metadata
    posted_date = Column(DateTime(timezone=True))
    available_date = Column(Date)
    images = Column(JSONB, default=list)  # Array of image URLs
    contact_info = Column(JSONB)  # {"email": "...", "phone": "..."}
    
    # FlatFinder-specific fields
    is_scam = Column(Boolean, default=False)
    scam_reasons = Column(JSONB, default=list)
    gem_score = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    matches = relationship("UserMatch", back_populates="listing", cascade="all, delete-orphan")


class UserMatch(Base):
    __tablename__ = "user_matches"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    listing_id = Column(PGUUID(as_uuid=True), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    
    match_score = Column(Float, default=0.0)
    user_status = Column(String(20), default="new")  # new, interested, not_interested, contacted
    notes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="matches")
    listing = relationship("Listing", back_populates="matches")


class OutreachActivity(Base):
    __tablename__ = "outreach_activities"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    listing_id = Column(PGUUID(as_uuid=True), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    
    activity_type = Column(String(50), nullable=False)  # "email_sent", "response_received", "viewing_scheduled"
    status = Column(String(20), default="pending")  # pending, sent, replied, scheduled, failed
    
    message_content = Column(Text)
    response_content = Column(Text)
    
    sent_at = Column(DateTime(timezone=True))
    response_received_at = Column(DateTime(timezone=True))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="outreach_activities")


# ==================== Pydantic Schemas ====================

# User Schemas
class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    is_active: bool
    is_verified: bool
    created_at: datetime

class UserLogin(BaseModel):
    email: EmailStr
    password: str


# UserProfile Schemas
class UserProfileBase(BaseModel):
    target_city: str
    monthly_income: Optional[int] = None
    desired_bedrooms: Optional[int] = None
    move_in_date: Optional[date] = None
    neighborhoods: List[str] = []
    must_haves: List[str] = []
    dealbreakers: List[str] = []
    vibe_check_keywords: List[str] = []
    work_address: Optional[str] = None
    max_commute_minutes: Optional[int] = 30
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None

class UserProfileCreate(UserProfileBase):
    pass

class UserProfileUpdate(BaseModel):
    target_city: Optional[str] = None
    monthly_income: Optional[int] = None
    desired_bedrooms: Optional[int] = None
    move_in_date: Optional[date] = None
    neighborhoods: Optional[List[str]] = None
    must_haves: Optional[List[str]] = None
    dealbreakers: Optional[List[str]] = None
    vibe_check_keywords: Optional[List[str]] = None
    work_address: Optional[str] = None
    max_commute_minutes: Optional[int] = None
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None

class UserProfileResponse(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


# Listing Schemas
class ListingBase(BaseModel):
    title: str
    price: int
    bedrooms: Optional[int] = None
    bathrooms: Optional[float] = None
    address: Optional[str] = None
    neighborhood: Optional[str] = None
    city: str

class ListingCreate(ListingBase):
    external_id: str
    source: str
    url: str
    description: Optional[str] = None
    square_feet: Optional[int] = None
    posted_date: Optional[datetime] = None
    available_date: Optional[date] = None
    images: List[str] = []
    contact_info: Optional[Dict[str, Any]] = None

class ListingResponse(ListingBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    external_id: str
    source: str
    url: str
    description: Optional[str] = None
    square_feet: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    posted_date: Optional[datetime] = None
    available_date: Optional[date] = None
    images: List[str] = []
    contact_info: Optional[Dict[str, Any]] = None
    is_scam: bool
    scam_reasons: List[str] = []
    gem_score: float
    created_at: datetime
    updated_at: datetime


# UserMatch Schemas
class UserMatchBase(BaseModel):
    match_score: float = 0.0
    user_status: str = "new"
    notes: Optional[str] = None

class UserMatchCreate(UserMatchBase):
    listing_id: UUID

class UserMatchUpdate(BaseModel):
    user_status: Optional[str] = None
    notes: Optional[str] = None

class UserMatchResponse(UserMatchBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    listing_id: UUID
    created_at: datetime
    updated_at: datetime
    listing: Optional[ListingResponse] = None


# OutreachActivity Schemas
class OutreachActivityBase(BaseModel):
    activity_type: str
    message_content: Optional[str] = None

class OutreachActivityCreate(OutreachActivityBase):
    listing_id: UUID

class OutreachActivityResponse(OutreachActivityBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    listing_id: UUID
    status: str
    response_content: Optional[str] = None
    sent_at: Optional[datetime] = None
    response_received_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


# Utility functions for password hashing
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)