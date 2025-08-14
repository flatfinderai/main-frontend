"""
FlatFinder Matching Engine - Gem Score Algorithm
Intelligent matching system that scores listings against user preferences
"""

import math
import logging
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, date, timedelta
import re

from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from sqlalchemy.orm import Session
from textblob import TextBlob

from ..models import Listing, UserProfile, UserMatch, User


class MatchingEngine:
    """
    AI-powered matching engine that calculates "Gem Scores" for listings
    
    Scoring factors:
    1. Price match (30%)
    2. Location/Neighborhood match (25%)
    3. Commute time (20%)
    4. Must-haves/Dealbreakers (15%)
    5. Vibe check (10%)
    """
    
    def __init__(self):
        self.logger = logging.getLogger("matching_engine")
        self.geocoder = Nominatim(user_agent="flatfinder")
        
        # Weights for different scoring factors
        self.weights = {
            "price_match": 0.30,
            "location_match": 0.25,
            "commute_match": 0.20,
            "requirements_match": 0.15,
            "vibe_match": 0.10
        }
    
    def calculate_gem_score(
        self, 
        listing: Listing, 
        user_profile: UserProfile
    ) -> Dict[str, Any]:
        """
        Calculate the comprehensive Gem Score for a listing against a user profile
        
        Returns:
            Dictionary with overall score and breakdown by category
        """
        scores = {}
        
        # 1. Price Match Score
        scores["price"] = self._calculate_price_score(listing, user_profile)
        
        # 2. Location Match Score
        scores["location"] = self._calculate_location_score(listing, user_profile)
        
        # 3. Commute Match Score
        scores["commute"] = self._calculate_commute_score(listing, user_profile)
        
        # 4. Requirements Match Score (must-haves, dealbreakers)
        scores["requirements"] = self._calculate_requirements_score(listing, user_profile)
        
        # 5. Vibe Match Score (keywords, sentiment)
        scores["vibe"] = self._calculate_vibe_score(listing, user_profile)
        
        # Calculate weighted overall score
        overall_score = sum(
            scores[category] * self.weights[f"{category}_match"]
            for category in scores.keys()
        )
        
        return {
            "overall_score": round(overall_score, 3),
            "breakdown": scores,
            "explanation": self._generate_explanation(scores, user_profile)
        }
    
    def _calculate_price_score(self, listing: Listing, user_profile: UserProfile) -> float:
        """Calculate price match score (0.0 to 1.0)"""
        if not listing.price:
            return 0.0
        
        budget_min = user_profile.budget_min or 0
        budget_max = user_profile.budget_max or float('inf')
        
        price = listing.price
        
        # Perfect score if within budget
        if budget_min <= price <= budget_max:
            # Extra points for being in the lower part of budget range
            if budget_max > budget_min:
                position_in_range = (price - budget_min) / (budget_max - budget_min)
                # Score from 0.8 to 1.0, with lower prices getting higher scores
                return 1.0 - (position_in_range * 0.2)
            return 1.0
        
        # Penalty for being over budget (steep decline)
        if price > budget_max:
            overage_ratio = (price - budget_max) / budget_max
            return max(0.0, 0.5 - overage_ratio)  # Rapid decline
        
        # Penalty for being under minimum (might be suspicious)
        if price < budget_min:
            underage_ratio = (budget_min - price) / budget_min
            return max(0.0, 0.7 - underage_ratio)
        
        return 0.0
    
    def _calculate_location_score(self, listing: Listing, user_profile: UserProfile) -> float:
        """Calculate location/neighborhood match score"""
        if not user_profile.neighborhoods:
            return 0.5  # Neutral score if no preferences
        
        score = 0.0
        listing_neighborhood = (listing.neighborhood or "").lower()
        listing_address = (listing.address or "").lower()
        
        # Direct neighborhood matches
        for preferred_neighborhood in user_profile.neighborhoods:
            neighborhood_lower = preferred_neighborhood.lower()
            
            # Exact match
            if neighborhood_lower in listing_neighborhood:
                score = max(score, 1.0)
                break
            
            # Partial match in address
            if neighborhood_lower in listing_address:
                score = max(score, 0.8)
            
            # Fuzzy match (basic)
            if self._fuzzy_location_match(neighborhood_lower, listing_neighborhood):
                score = max(score, 0.6)
        
        return score
    
    def _calculate_commute_score(self, listing: Listing, user_profile: UserProfile) -> float:
        """Calculate commute time score"""
        if not user_profile.work_address or not listing.address:
            return 0.5  # Neutral if no work address or listing address
        
        try:
            # Get coordinates for both addresses
            work_coords = self._geocode_address(user_profile.work_address)
            listing_coords = self._geocode_address(listing.address)
            
            if not work_coords or not listing_coords:
                return 0.5
            
            # Calculate distance
            distance_km = geodesic(work_coords, listing_coords).kilometers
            
            # Estimate commute time (rough approximation)
            # Assume average speed of 30 km/h in the city
            estimated_commute_minutes = (distance_km / 30) * 60
            
            max_commute = user_profile.max_commute_minutes or 30
            
            if estimated_commute_minutes <= max_commute:
                # Score based on how much under the max commute it is
                ratio = estimated_commute_minutes / max_commute
                return 1.0 - (ratio * 0.3)  # Score from 0.7 to 1.0
            else:
                # Penalty for exceeding max commute
                excess_ratio = (estimated_commute_minutes - max_commute) / max_commute
                return max(0.0, 0.5 - excess_ratio)
        
        except Exception as e:
            self.logger.warning(f"Error calculating commute score: {e}")
            return 0.5
    
    def _calculate_requirements_score(self, listing: Listing, user_profile: UserProfile) -> float:
        """Calculate score based on must-haves and dealbreakers"""
        score = 1.0
        
        listing_text = f"{listing.title} {listing.description or ''}".lower()
        
        # Check must-haves
        must_haves = user_profile.must_haves or []
        if must_haves:
            must_have_score = 0.0
            for requirement in must_haves:
                if self._check_requirement_in_listing(requirement, listing_text, listing):
                    must_have_score += 1.0 / len(must_haves)
            
            # Must-haves are critical - low score if many are missing
            score *= (0.5 + must_have_score * 0.5)
        
        # Check dealbreakers
        dealbreakers = user_profile.dealbreakers or []
        for dealbreaker in dealbreakers:
            if self._check_requirement_in_listing(dealbreaker, listing_text, listing):
                score *= 0.1  # Severe penalty for dealbreakers
                break
        
        # Bedroom requirement
        if user_profile.desired_bedrooms and listing.bedrooms:
            if listing.bedrooms >= user_profile.desired_bedrooms:
                score *= 1.1  # Bonus for meeting bedroom requirement
            else:
                bedroom_deficit = user_profile.desired_bedrooms - listing.bedrooms
                score *= max(0.3, 1.0 - (bedroom_deficit * 0.3))  # Penalty for fewer bedrooms
        
        return min(1.0, score)
    
    def _calculate_vibe_score(self, listing: Listing, user_profile: UserProfile) -> float:
        """Calculate vibe/keyword match score"""
        if not user_profile.vibe_check_keywords:
            return 0.5  # Neutral score if no vibe preferences
        
        listing_text = f"{listing.title} {listing.description or ''}".lower()
        
        keyword_matches = 0
        total_keywords = len(user_profile.vibe_check_keywords)
        
        for vibe_keyword in user_profile.vibe_check_keywords:
            keyword_lower = vibe_keyword.lower()
            
            # Direct keyword match
            if keyword_lower in listing_text:
                keyword_matches += 1
            
            # Semantic matches (basic synonyms)
            elif self._check_semantic_match(keyword_lower, listing_text):
                keyword_matches += 0.7
        
        # Calculate vibe score
        base_score = keyword_matches / total_keywords
        
        # Bonus for sentiment analysis if description exists
        if listing.description:
            try:
                blob = TextBlob(listing.description)
                sentiment = blob.sentiment.polarity  # -1 to 1
                # Positive sentiment gives a small bonus
                sentiment_bonus = max(0, sentiment) * 0.2
                base_score += sentiment_bonus
            except:
                pass
        
        return min(1.0, base_score)
    
    def _check_requirement_in_listing(
        self, 
        requirement: str, 
        listing_text: str, 
        listing: Listing
    ) -> bool:
        """Check if a requirement is mentioned in the listing"""
        req_lower = requirement.lower()
        
        # Common requirement mappings
        requirement_mappings = {
            "pet_friendly": ["pet", "dog", "cat", "pets ok", "pet friendly"],
            "parking": ["parking", "garage", "spot", "spaces"],
            "laundry": ["laundry", "washer", "dryer", "w/d"],
            "gym": ["gym", "fitness", "exercise"],
            "pool": ["pool", "swimming"],
            "balcony": ["balcony", "patio", "deck", "terrace"],
            "elevator": ["elevator", "lift"],
            "doorman": ["doorman", "concierge", "security"],
            "dishwasher": ["dishwasher"],
            "air_conditioning": ["ac", "air conditioning", "a/c", "central air"],
        }
        
        # Check direct match
        if req_lower in listing_text:
            return True
        
        # Check mapped terms
        if req_lower in requirement_mappings:
            for term in requirement_mappings[req_lower]:
                if term in listing_text:
                    return True
        
        return False
    
    def _check_semantic_match(self, keyword: str, listing_text: str) -> bool:
        """Basic semantic matching for vibe keywords"""
        semantic_mappings = {
            "natural light": ["bright", "sunny", "windows", "light", "airy"],
            "modern": ["updated", "renovated", "contemporary", "new"],
            "quiet": ["peaceful", "tranquil", "serene", "calm"],
            "cozy": ["warm", "comfortable", "intimate", "charming"],
            "spacious": ["large", "big", "roomy", "open"],
            "luxury": ["high-end", "premium", "upscale", "deluxe"],
            "vintage": ["historic", "classic", "original", "character"],
        }
        
        if keyword in semantic_mappings:
            for synonym in semantic_mappings[keyword]:
                if synonym in listing_text:
                    return True
        
        return False
    
    def _fuzzy_location_match(self, preferred: str, actual: str) -> bool:
        """Basic fuzzy matching for neighborhood names"""
        # Remove common suffixes and prefixes
        preferred_clean = re.sub(r'\b(north|south|east|west|upper|lower|downtown|uptown)\b', '', preferred).strip()
        actual_clean = re.sub(r'\b(north|south|east|west|upper|lower|downtown|uptown)\b', '', actual).strip()
        
        # Check if one is contained in the other
        return preferred_clean in actual_clean or actual_clean in preferred_clean
    
    def _geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """Geocode an address to get coordinates"""
        try:
            location = self.geocoder.geocode(address, timeout=10)
            if location:
                return (location.latitude, location.longitude)
        except Exception as e:
            self.logger.warning(f"Geocoding failed for {address}: {e}")
        
        return None
    
    def _generate_explanation(self, scores: Dict[str, float], user_profile: UserProfile) -> str:
        """Generate human-readable explanation of the match"""
        explanations = []
        
        if scores["price"] >= 0.8:
            explanations.append("Excellent price match for your budget")
        elif scores["price"] >= 0.6:
            explanations.append("Good price fit")
        elif scores["price"] < 0.4:
            explanations.append("Price may be outside your preferred range")
        
        if scores["location"] >= 0.8:
            explanations.append("Perfect neighborhood match")
        elif scores["location"] >= 0.6:
            explanations.append("Good location fit")
        
        if scores["commute"] >= 0.8:
            explanations.append("Excellent commute to work")
        elif scores["commute"] >= 0.6:
            explanations.append("Reasonable commute")
        
        if scores["requirements"] >= 0.8:
            explanations.append("Meets all your must-haves")
        elif scores["requirements"] < 0.4:
            explanations.append("Missing some important requirements")
        
        if scores["vibe"] >= 0.7:
            explanations.append("Great vibe match with your keywords")
        
        return "; ".join(explanations) if explanations else "Mixed match - review details"
    
    def find_matches_for_user(
        self, 
        db: Session, 
        user: User, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Find and score the best matches for a user"""
        
        # Get user profile
        user_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        if not user_profile:
            return []
        
        # Get recent, non-scam listings in the user's target city
        listings_query = db.query(Listing).filter(
            Listing.city.ilike(f"%{user_profile.target_city}%"),
            Listing.is_scam == False,
            Listing.price.isnot(None)
        )
        
        # Filter by price range if specified
        if user_profile.budget_min:
            listings_query = listings_query.filter(Listing.price >= user_profile.budget_min * 0.8)
        if user_profile.budget_max:
            listings_query = listings_query.filter(Listing.price <= user_profile.budget_max * 1.2)
        
        # Get recent listings
        seven_days_ago = datetime.now() - timedelta(days=7)
        listings = listings_query.filter(
            Listing.created_at >= seven_days_ago
        ).limit(limit * 2).all()  # Get more than needed for filtering
        
        # Calculate scores for all listings
        scored_matches = []
        for listing in listings:
            try:
                score_data = self.calculate_gem_score(listing, user_profile)
                
                # Only include matches above a threshold
                if score_data["overall_score"] >= 0.4:
                    scored_matches.append({
                        "listing": listing,
                        "score_data": score_data,
                        "overall_score": score_data["overall_score"]
                    })
            except Exception as e:
                self.logger.error(f"Error scoring listing {listing.id}: {e}")
                continue
        
        # Sort by score and return top matches
        scored_matches.sort(key=lambda x: x["overall_score"], reverse=True)
        return scored_matches[:limit]
    
    def save_user_matches(
        self, 
        db: Session, 
        user: User, 
        scored_matches: List[Dict[str, Any]]
    ) -> int:
        """Save user matches to database"""
        saved_count = 0
        
        for match_data in scored_matches:
            try:
                listing = match_data["listing"]
                score_data = match_data["score_data"]
                
                # Check if match already exists
                existing_match = db.query(UserMatch).filter(
                    UserMatch.user_id == user.id,
                    UserMatch.listing_id == listing.id
                ).first()
                
                if existing_match:
                    # Update existing match
                    existing_match.match_score = score_data["overall_score"]
                    existing_match.updated_at = datetime.now()
                else:
                    # Create new match
                    user_match = UserMatch(
                        user_id=user.id,
                        listing_id=listing.id,
                        match_score=score_data["overall_score"],
                        user_status="new"
                    )
                    db.add(user_match)
                
                # Update listing's gem score
                listing.gem_score = score_data["overall_score"]
                
                db.commit()
                saved_count += 1
                
            except Exception as e:
                self.logger.error(f"Error saving match: {e}")
                db.rollback()
                continue
        
        return saved_count