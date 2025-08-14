"""
FlatFinder Shield - AI-powered scam detection system
Implements multiple layers of protection against rental scams
"""

import re
import logging
import statistics
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime, timedelta

import requests
from sqlalchemy.orm import Session
from textblob import TextBlob

from ..models import Listing


class ScamDetectionService:
    """
    Multi-layered scam detection system for rental listings
    
    Detection layers:
    1. Price anomaly detection
    2. NLP-based scam language detection
    3. Image reverse search (placeholder)
    4. Contact information validation
    5. Behavioral pattern analysis
    """
    
    # Scam language patterns (common phrases used in rental scams)
    SCAM_PATTERNS = [
        # Urgency and pressure tactics
        r"urgent|asap|immediate|hurry|limited time|act fast",
        r"first come first serve|won't last long|going fast",
        
        # Payment red flags
        r"wire transfer|western union|moneygram|gift card|bitcoin|cryptocurrency",
        r"deposit before viewing|pay upfront|send money first",
        r"no viewing necessary|keys will be mailed|remote viewing only",
        
        # Too-good-to-be-true indicators
        r"below market|steal|incredible deal|unbeatable price|way below",
        r"motivated seller|must sell|desperate|relocating urgently",
        
        # Suspicious contact methods
        r"contact.*overseas|currently abroad|out of country|traveling",
        r"god bless|blessed|religious references",
        
        # Generic/template language
        r"dear friend|dear tenant|hello dear|greetings",
        r"am\s+\w+\s+years\s+old|my name is|i am a|widow|widower",
        
        # Spelling/grammar red flags
        r"appartment|accomodation|facillity|seperate|intrested",
    ]
    
    # Legitimate real estate keywords (reduce false positives)
    LEGITIMATE_PATTERNS = [
        r"property management|real estate|realtor|broker|agent",
        r"showing|tour|viewing|inspection|application",
        r"lease|rental agreement|tenant screening|credit check",
    ]
    
    def __init__(self):
        self.logger = logging.getLogger("scam_detection")
    
    def analyze_listing(self, listing: Listing, market_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Comprehensive scam analysis of a listing
        
        Args:
            listing: The listing to analyze
            market_data: Market statistics for the area (median price, etc.)
            
        Returns:
            Dictionary with scam analysis results
        """
        results = {
            "is_scam": False,
            "confidence_score": 0.0,  # 0-1, higher = more likely scam
            "scam_reasons": [],
            "analysis_details": {}
        }
        
        # 1. Price anomaly detection
        price_analysis = self._analyze_price_anomaly(listing, market_data)
        if price_analysis["is_anomaly"]:
            results["confidence_score"] += 0.4
            results["scam_reasons"].append("price_anomaly")
            results["analysis_details"]["price_anomaly"] = price_analysis
        
        # 2. Language analysis
        language_analysis = self._analyze_scam_language(listing)
        if language_analysis["scam_indicators"] > 0:
            score_increase = min(0.3, language_analysis["scam_indicators"] * 0.1)
            results["confidence_score"] += score_increase
            results["scam_reasons"].append("suspicious_language")
            results["analysis_details"]["language_analysis"] = language_analysis
        
        # 3. Contact information validation
        contact_analysis = self._analyze_contact_info(listing)
        if contact_analysis["red_flags"] > 0:
            score_increase = min(0.2, contact_analysis["red_flags"] * 0.1)
            results["confidence_score"] += score_increase
            results["scam_reasons"].append("suspicious_contact")
            results["analysis_details"]["contact_analysis"] = contact_analysis
        
        # 4. Image analysis (placeholder for reverse image search)
        image_analysis = self._analyze_images(listing)
        if image_analysis["suspicious"]:
            results["confidence_score"] += 0.3
            results["scam_reasons"].append("suspicious_images")
            results["analysis_details"]["image_analysis"] = image_analysis
        
        # 5. Listing quality analysis
        quality_analysis = self._analyze_listing_quality(listing)
        if quality_analysis["quality_score"] < 0.3:
            results["confidence_score"] += 0.2
            results["scam_reasons"].append("poor_quality")
            results["analysis_details"]["quality_analysis"] = quality_analysis
        
        # Final determination
        results["confidence_score"] = min(1.0, results["confidence_score"])
        results["is_scam"] = results["confidence_score"] > 0.6
        
        return results
    
    def _analyze_price_anomaly(self, listing: Listing, market_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Detect price anomalies that could indicate scams"""
        result = {"is_anomaly": False, "anomaly_type": None, "details": {}}
        
        if not listing.price:
            return result
        
        # Basic sanity checks
        if listing.price < 100:  # Unrealistically low
            result["is_anomaly"] = True
            result["anomaly_type"] = "unrealistically_low"
            result["details"]["message"] = f"Price ${listing.price} is unrealistically low"
            return result
        
        if listing.price > 50000:  # Unrealistically high
            result["is_anomaly"] = True
            result["anomaly_type"] = "unrealistically_high"
            result["details"]["message"] = f"Price ${listing.price} is unrealistically high"
            return result
        
        # Market comparison (if market data available)
        if market_data and "median_price" in market_data:
            median_price = market_data["median_price"]
            price_ratio = listing.price / median_price
            
            # More than 50% below market median is suspicious
            if price_ratio < 0.5:
                result["is_anomaly"] = True
                result["anomaly_type"] = "below_market"
                result["details"]["market_ratio"] = price_ratio
                result["details"]["median_price"] = median_price
        
        return result
    
    def _analyze_scam_language(self, listing: Listing) -> Dict[str, Any]:
        """Analyze listing text for scam language patterns"""
        text = f"{listing.title} {listing.description or ''}".lower()
        
        result = {
            "scam_indicators": 0,
            "legitimate_indicators": 0,
            "patterns_found": [],
            "grammar_issues": 0
        }
        
        # Check for scam patterns
        for pattern in self.SCAM_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                result["scam_indicators"] += len(matches)
                result["patterns_found"].extend(matches)
        
        # Check for legitimate patterns (reduce false positives)
        for pattern in self.LEGITIMATE_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                result["legitimate_indicators"] += len(matches)
        
        # Basic grammar/spelling analysis
        if listing.description:
            blob = TextBlob(listing.description)
            # Simple heuristic: check for obvious grammar issues
            sentences = blob.sentences
            if sentences:
                avg_sentiment = statistics.mean([s.sentiment.polarity for s in sentences])
                result["sentiment"] = avg_sentiment
                
                # Count potential grammar issues (very basic)
                grammar_issues = 0
                for sentence in sentences:
                    words = sentence.words
                    # Check for repeated words (common in scam templates)
                    if len(words) != len(set(words.lower())):
                        grammar_issues += 1
                
                result["grammar_issues"] = grammar_issues
        
        return result
    
    def _analyze_contact_info(self, listing: Listing) -> Dict[str, Any]:
        """Analyze contact information for red flags"""
        result = {"red_flags": 0, "issues": []}
        
        if not listing.contact_info:
            result["red_flags"] += 1
            result["issues"].append("no_contact_info")
            return result
        
        contact_info = listing.contact_info
        
        # Check email patterns
        if "email" in contact_info:
            email = contact_info["email"].lower()
            
            # Generic email providers with suspicious patterns
            suspicious_email_patterns = [
                r"@yahoo\.com$",  # Not inherently suspicious, but check pattern
                r"@hotmail\.com$",
                r"@outlook\.com$",
                r"\d{4,}",  # Long sequences of numbers
                r"[a-z]{1,2}\d+@",  # Very short name + numbers
            ]
            
            for pattern in suspicious_email_patterns:
                if re.search(pattern, email):
                    result["red_flags"] += 0.5
                    result["issues"].append(f"suspicious_email_pattern: {pattern}")
        
        # Check phone patterns
        if "phone" in contact_info:
            phone = contact_info["phone"]
            
            # Look for suspicious phone patterns
            if not re.search(r"\(\d{3}\)\s*\d{3}-\d{4}|\d{3}-\d{3}-\d{4}|\+1", phone):
                result["red_flags"] += 0.5
                result["issues"].append("unusual_phone_format")
        
        return result
    
    def _analyze_images(self, listing: Listing) -> Dict[str, Any]:
        """
        Analyze images for potential scam indicators
        Note: This is a placeholder for reverse image search functionality
        """
        result = {"suspicious": False, "issues": []}
        
        if not listing.images or len(listing.images) == 0:
            result["suspicious"] = True
            result["issues"].append("no_images")
            return result
        
        # Check for too many images (sometimes stock photos)
        if len(listing.images) > 20:
            result["suspicious"] = True
            result["issues"].append("excessive_images")
        
        # Check for very few images
        if len(listing.images) < 3:
            result["issues"].append("few_images")
        
        # Placeholder for reverse image search
        # In production, this would:
        # 1. Use Google Images API or TinEye to check if images appear elsewhere
        # 2. Detect if images are stock photos
        # 3. Check if images match the location claimed
        
        return result
    
    def _analyze_listing_quality(self, listing: Listing) -> Dict[str, Any]:
        """Analyze overall listing quality"""
        quality_score = 1.0
        issues = []
        
        # Check title quality
        if not listing.title or len(listing.title.strip()) < 10:
            quality_score -= 0.2
            issues.append("poor_title")
        
        # Check description quality
        if not listing.description or len(listing.description.strip()) < 50:
            quality_score -= 0.3
            issues.append("poor_description")
        
        # Check if basic details are missing
        missing_details = 0
        if not listing.bedrooms:
            missing_details += 1
        if not listing.address:
            missing_details += 1
        if not listing.neighborhood:
            missing_details += 1
        
        if missing_details > 0:
            quality_score -= missing_details * 0.1
            issues.append(f"missing_{missing_details}_details")
        
        return {
            "quality_score": max(0, quality_score),
            "issues": issues
        }
    
    def get_market_statistics(self, db: Session, city: str, neighborhood: str = None) -> Dict[str, Any]:
        """Get market statistics for price anomaly detection"""
        try:
            # Build query for similar listings
            query = db.query(Listing).filter(
                Listing.city.ilike(f"%{city}%"),
                Listing.is_scam == False,
                Listing.price.isnot(None),
                Listing.price > 0
            )
            
            if neighborhood:
                query = query.filter(Listing.neighborhood.ilike(f"%{neighborhood}%"))
            
            # Get recent listings (last 30 days)
            thirty_days_ago = datetime.now() - timedelta(days=30)
            query = query.filter(Listing.created_at >= thirty_days_ago)
            
            listings = query.all()
            
            if not listings:
                return {}
            
            prices = [listing.price for listing in listings]
            
            return {
                "median_price": statistics.median(prices),
                "mean_price": statistics.mean(prices),
                "price_std": statistics.stdev(prices) if len(prices) > 1 else 0,
                "min_price": min(prices),
                "max_price": max(prices),
                "sample_size": len(prices)
            }
        
        except Exception as e:
            self.logger.error(f"Error calculating market statistics: {e}")
            return {}
    
    def batch_analyze_listings(self, db: Session, limit: int = 100) -> Dict[str, int]:
        """Analyze a batch of listings for scam detection"""
        stats = {"analyzed": 0, "scams_detected": 0, "updated": 0}
        
        # Get unanalyzed listings
        listings = db.query(Listing).filter(
            Listing.is_scam == False,
            # Add a condition to only re-analyze if needed
        ).limit(limit).all()
        
        for listing in listings:
            try:
                # Get market data for this listing's area
                market_data = self.get_market_statistics(
                    db, listing.city, listing.neighborhood
                )
                
                # Analyze the listing
                analysis = self.analyze_listing(listing, market_data)
                
                # Update the listing
                listing.is_scam = analysis["is_scam"]
                listing.scam_reasons = analysis["scam_reasons"]
                
                stats["analyzed"] += 1
                if analysis["is_scam"]:
                    stats["scams_detected"] += 1
                    
                db.commit()
                stats["updated"] += 1
                
            except Exception as e:
                self.logger.error(f"Error analyzing listing {listing.id}: {e}")
                db.rollback()
                continue
        
        return stats