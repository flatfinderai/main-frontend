"""
Scraper service for coordinating all listing ingestion
"""

import asyncio
import logging
from typing import Dict, List
from datetime import datetime

from sqlalchemy.orm import Session

from .base_scraper import ListingService
from .craigslist_scraper import CraigslistScraper
from ..database import get_db


class ScraperService:
    """Service to coordinate scraping from multiple sources"""
    
    SCRAPER_CLASSES = {
        'craigslist': CraigslistScraper,
    }
    
    def __init__(self):
        self.logger = logging.getLogger("scraper_service")
    
    async def scrape_city(
        self, 
        city: str, 
        sources: List[str] = None, 
        max_pages: int = 5
    ) -> Dict[str, Dict[str, int]]:
        """
        Scrape listings for a city from multiple sources
        
        Args:
            city: City name to scrape
            sources: List of sources to scrape from. If None, scrapes from all available sources
            max_pages: Maximum pages to scrape per source
            
        Returns:
            Dictionary with stats for each source
        """
        if sources is None:
            sources = list(self.SCRAPER_CLASSES.keys())
        
        results = {}
        
        for source in sources:
            if source not in self.SCRAPER_CLASSES:
                self.logger.warning(f"Unknown scraper source: {source}")
                continue
            
            try:
                scraper_class = self.SCRAPER_CLASSES[source]
                
                async with scraper_class(city) as scraper:
                    self.logger.info(f"Starting {source} scraping for {city}")
                    
                    # Scrape listings
                    listings = await scraper.scrape_all_listings(max_pages)
                    
                    # Save to database
                    db = next(get_db())
                    try:
                        stats = ListingService.save_listings(db, listings)
                        results[source] = stats
                        
                        self.logger.info(
                            f"{source} scraping complete for {city}: "
                            f"Created {stats['created']}, Updated {stats['updated']}, "
                            f"Skipped {stats['skipped']}"
                        )
                    finally:
                        db.close()
            
            except Exception as e:
                self.logger.error(f"Error scraping {source} for {city}: {e}")
                results[source] = {"created": 0, "updated": 0, "skipped": 0, "error": str(e)}
        
        return results
    
    async def scrape_multiple_cities(
        self,
        cities: List[str],
        sources: List[str] = None,
        max_pages: int = 5
    ) -> Dict[str, Dict[str, Dict[str, int]]]:
        """
        Scrape listings for multiple cities
        
        Args:
            cities: List of cities to scrape
            sources: List of sources to scrape from
            max_pages: Maximum pages to scrape per source
            
        Returns:
            Nested dictionary with results for each city and source
        """
        results = {}
        
        for city in cities:
            self.logger.info(f"Starting scraping for {city}")
            city_results = await self.scrape_city(city, sources, max_pages)
            results[city] = city_results
            
            # Rate limiting between cities
            await asyncio.sleep(5)
        
        return results


class ScheduledScrapingService:
    """Service for scheduled/automated scraping"""
    
    def __init__(self):
        self.scraper_service = ScraperService()
        self.logger = logging.getLogger("scheduled_scraper")
    
    async def run_scheduled_scraping(
        self,
        cities: List[str],
        interval_minutes: int = 15
    ):
        """
        Run scheduled scraping at regular intervals
        
        Args:
            cities: Cities to scrape
            interval_minutes: Interval between scraping runs
        """
        self.logger.info(f"Starting scheduled scraping for cities: {cities}")
        self.logger.info(f"Scraping interval: {interval_minutes} minutes")
        
        while True:
            try:
                start_time = datetime.now()
                self.logger.info(f"Starting scraping run at {start_time}")
                
                results = await self.scraper_service.scrape_multiple_cities(
                    cities=cities,
                    max_pages=3  # Fewer pages for frequent scraping
                )
                
                # Log summary
                total_created = sum(
                    city_results.get(source, {}).get('created', 0)
                    for city_results in results.values()
                    for source in city_results.keys()
                )
                total_updated = sum(
                    city_results.get(source, {}).get('updated', 0)
                    for city_results in results.values()
                    for source in city_results.keys()
                )
                
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                self.logger.info(
                    f"Scraping run completed in {duration:.1f}s. "
                    f"Created: {total_created}, Updated: {total_updated}"
                )
                
                # Wait for next run
                await asyncio.sleep(interval_minutes * 60)
                
            except Exception as e:
                self.logger.error(f"Error in scheduled scraping: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying


# Convenience function for running scraping
async def run_scraping(cities: List[str], sources: List[str] = None, max_pages: int = 5):
    """Convenience function to run scraping for cities"""
    service = ScraperService()
    return await service.scrape_multiple_cities(cities, sources, max_pages)