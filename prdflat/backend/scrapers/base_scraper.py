"""
Base scraper class and utilities for FlatFinder listing ingestion
"""

import asyncio
import aiohttp
import logging
from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
import re

from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ..models import Listing, ListingCreate
from ..database import get_db


@dataclass
class ScrapedListing:
    """Data class for scraped listing information"""
    external_id: str
    source: str
    url: str
    title: str
    price: int
    bedrooms: Optional[int] = None
    bathrooms: Optional[float] = None
    square_feet: Optional[int] = None
    description: Optional[str] = None
    address: Optional[str] = None
    neighborhood: Optional[str] = None
    city: str = ""
    posted_date: Optional[datetime] = None
    available_date: Optional[date] = None
    images: List[str] = None
    contact_info: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.images is None:
            self.images = []


class BaseScraper(ABC):
    """Base class for all rental listing scrapers"""
    
    def __init__(self, city: str):
        self.city = city
        self.source_name = self.__class__.__name__.replace('Scraper', '').lower()
        self.logger = logging.getLogger(f"scraper.{self.source_name}")
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Common headers to avoid detection
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    @abstractmethod
    async def get_listing_urls(self, max_pages: int = 5) -> List[str]:
        """Get list of individual listing URLs to scrape"""
        pass
    
    @abstractmethod
    async def scrape_listing(self, url: str) -> Optional[ScrapedListing]:
        """Scrape individual listing details"""
        pass
    
    async def scrape_all_listings(self, max_pages: int = 5) -> List[ScrapedListing]:
        """Scrape all listings from the source"""
        self.logger.info(f"Starting scraping for {self.city} on {self.source_name}")
        
        try:
            # Get all listing URLs
            listing_urls = await self.get_listing_urls(max_pages)
            self.logger.info(f"Found {len(listing_urls)} listings to scrape")
            
            # Scrape each listing
            listings = []
            for i, url in enumerate(listing_urls, 1):
                try:
                    listing = await self.scrape_listing(url)
                    if listing:
                        listings.append(listing)
                    
                    # Rate limiting
                    if i % 10 == 0:
                        self.logger.info(f"Scraped {i}/{len(listing_urls)} listings")
                        await asyncio.sleep(1)
                    
                except Exception as e:
                    self.logger.error(f"Error scraping listing {url}: {e}")
                    continue
            
            self.logger.info(f"Successfully scraped {len(listings)} listings")
            return listings
            
        except Exception as e:
            self.logger.error(f"Error during scraping: {e}")
            return []
    
    def clean_price(self, price_text: str) -> Optional[int]:
        """Extract numeric price from text"""
        if not price_text:
            return None
        
        # Remove currency symbols and extract numbers
        price_match = re.search(r'[\d,]+', price_text.replace(',', ''))
        if price_match:
            try:
                return int(price_match.group().replace(',', ''))
            except ValueError:
                return None
        return None
    
    def clean_bedrooms(self, bedroom_text: str) -> Optional[int]:
        """Extract number of bedrooms from text"""
        if not bedroom_text:
            return None
        
        # Look for patterns like "2br", "2 bed", "2 bedroom"
        bedroom_match = re.search(r'(\d+)(?:\s*(?:br|bed|bedroom))', bedroom_text.lower())
        if bedroom_match:
            return int(bedroom_match.group(1))
        return None
    
    def clean_bathrooms(self, bathroom_text: str) -> Optional[float]:
        """Extract number of bathrooms from text"""
        if not bathroom_text:
            return None
        
        # Look for patterns like "1.5ba", "2 bath", "1.5 bathroom"
        bathroom_match = re.search(r'(\d+(?:\.\d+)?)(?:\s*(?:ba|bath|bathroom))', bathroom_text.lower())
        if bathroom_match:
            return float(bathroom_match.group(1))
        return None
    
    def clean_square_feet(self, sqft_text: str) -> Optional[int]:
        """Extract square footage from text"""
        if not sqft_text:
            return None
        
        # Look for patterns like "1200sqft", "1200 sq ft"
        sqft_match = re.search(r'(\d+)(?:\s*(?:sqft|sq\.?\s*ft\.?|square\s+feet))', sqft_text.lower())
        if sqft_match:
            return int(sqft_match.group(1))
        return None


class ListingService:
    """Service for managing listings in the database"""
    
    @staticmethod
    def save_listings(db: Session, listings: List[ScrapedListing]) -> Dict[str, int]:
        """Save scraped listings to database"""
        stats = {"created": 0, "updated": 0, "skipped": 0}
        
        for scraped_listing in listings:
            try:
                # Check if listing already exists
                existing = db.query(Listing).filter(
                    Listing.external_id == scraped_listing.external_id,
                    Listing.source == scraped_listing.source
                ).first()
                
                listing_data = ListingCreate(
                    external_id=scraped_listing.external_id,
                    source=scraped_listing.source,
                    url=scraped_listing.url,
                    title=scraped_listing.title,
                    description=scraped_listing.description,
                    price=scraped_listing.price,
                    bedrooms=scraped_listing.bedrooms,
                    bathrooms=scraped_listing.bathrooms,
                    square_feet=scraped_listing.square_feet,
                    address=scraped_listing.address,
                    neighborhood=scraped_listing.neighborhood,
                    city=scraped_listing.city,
                    posted_date=scraped_listing.posted_date,
                    available_date=scraped_listing.available_date,
                    images=scraped_listing.images,
                    contact_info=scraped_listing.contact_info
                )
                
                if existing:
                    # Update existing listing
                    for field, value in listing_data.model_dump(exclude_unset=True).items():
                        if field not in ['external_id', 'source']:  # Don't update IDs
                            setattr(existing, field, value)
                    stats["updated"] += 1
                else:
                    # Create new listing
                    listing = Listing(**listing_data.model_dump())
                    db.add(listing)
                    stats["created"] += 1
                
                db.commit()
                
            except Exception as e:
                logging.error(f"Error saving listing {scraped_listing.external_id}: {e}")
                db.rollback()
                stats["skipped"] += 1
                continue
        
        return stats