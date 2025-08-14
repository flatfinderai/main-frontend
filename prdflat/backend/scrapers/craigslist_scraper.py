"""
Craigslist scraper for FlatFinder listing ingestion
"""

import asyncio
import re
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse, parse_qs

from bs4 import BeautifulSoup
import aiohttp

from .base_scraper import BaseScraper, ScrapedListing


class CraigslistScraper(BaseScraper):
    """Scraper for Craigslist apartment listings"""
    
    CITY_DOMAINS = {
        'new york': 'newyork.craigslist.org',
        'san francisco': 'sfbay.craigslist.org',
        'toronto': 'toronto.craigslist.org',
        'chicago': 'chicago.craigslist.org',
        'los angeles': 'losangeles.craigslist.org',
        'boston': 'boston.craigslist.org',
        'seattle': 'seattle.craigslist.org',
        'washington': 'washingtondc.craigslist.org'
    }
    
    def __init__(self, city: str):
        super().__init__(city)
        self.domain = self.CITY_DOMAINS.get(city.lower())
        if not self.domain:
            raise ValueError(f"City '{city}' not supported for Craigslist scraping")
        
        self.base_url = f"https://{self.domain}"
        self.search_url = f"{self.base_url}/search/apa"  # apartments for rent
    
    async def get_listing_urls(self, max_pages: int = 5) -> List[str]:
        """Get listing URLs from Craigslist search results"""
        listing_urls = []
        
        for page in range(max_pages):
            try:
                # Build search URL with pagination
                params = {
                    's': page * 120,  # Craigslist shows 120 results per page
                    'availabilityMode': '0',  # All dates
                    'sale_date': 'all dates'
                }
                
                search_params = '&'.join([f"{k}={v}" for k, v in params.items()])
                page_url = f"{self.search_url}?{search_params}"
                
                async with self.session.get(page_url) as response:
                    if response.status != 200:
                        self.logger.warning(f"Failed to fetch page {page}: HTTP {response.status}")
                        continue
                    
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Find all listing links
                    listings = soup.find_all('a', class_='result-title')
                    
                    if not listings:
                        self.logger.info(f"No more listings found on page {page}")
                        break
                    
                    page_urls = []
                    for listing in listings:
                        href = listing.get('href')
                        if href:
                            full_url = urljoin(self.base_url, href)
                            page_urls.append(full_url)
                    
                    listing_urls.extend(page_urls)
                    self.logger.info(f"Found {len(page_urls)} listings on page {page}")
                    
                    # Rate limiting
                    await asyncio.sleep(2)
            
            except Exception as e:
                self.logger.error(f"Error fetching page {page}: {e}")
                continue
        
        return listing_urls
    
    async def scrape_listing(self, url: str) -> Optional[ScrapedListing]:
        """Scrape individual Craigslist listing"""
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Extract external ID from URL
                external_id = url.split('/')[-1].replace('.html', '')
                
                # Extract title
                title_elem = soup.find('span', {'id': 'titletextonly'})
                title = title_elem.text.strip() if title_elem else "No title"
                
                # Extract price
                price_elem = soup.find('span', class_='price')
                price_text = price_elem.text.strip() if price_elem else ""
                price = self.clean_price(price_text)
                
                if not price:  # Skip listings without price
                    return None
                
                # Extract description
                description_elem = soup.find('section', {'id': 'postingbody'})
                description = ""
                if description_elem:
                    # Remove the "QR Code Link to This Post" text
                    for qr_elem in description_elem.find_all('div', class_='print-qrcode-container'):
                        qr_elem.decompose()
                    description = description_elem.get_text().strip()
                
                # Extract property details from housing attributes
                bedrooms = None
                bathrooms = None
                square_feet = None
                
                housing_elem = soup.find('span', class_='housing')
                if housing_elem:
                    housing_text = housing_elem.text.strip()
                    bedrooms = self.clean_bedrooms(housing_text)
                    bathrooms = self.clean_bathrooms(housing_text)
                    square_feet = self.clean_square_feet(housing_text)
                
                # Extract location information
                address = ""
                neighborhood = ""
                
                # Try to get address from map data
                map_elem = soup.find('div', {'id': 'map'})
                if map_elem:
                    address = map_elem.get('data-address', '')
                
                # Try to get neighborhood from breadcrumbs or other elements
                breadcrumb = soup.find('div', class_='breadcrumbs')
                if breadcrumb:
                    links = breadcrumb.find_all('a')
                    if len(links) > 2:  # Usually: craigslist > city > neighborhood
                        neighborhood = links[-1].text.strip()
                
                # Extract posting date
                posted_date = None
                time_elem = soup.find('time', class_='date')
                if time_elem:
                    date_str = time_elem.get('datetime')
                    if date_str:
                        try:
                            posted_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                        except ValueError:
                            pass
                
                # Extract images
                images = []
                image_elems = soup.find_all('img')
                for img in image_elems:
                    src = img.get('src')
                    if src and 'images.craigslist.org' in src:
                        images.append(src)
                
                # Extract contact info (if available)
                contact_info = {}
                reply_elem = soup.find('a', class_='reply-button')
                if reply_elem:
                    contact_info['reply_url'] = urljoin(self.base_url, reply_elem.get('href', ''))
                
                return ScrapedListing(
                    external_id=external_id,
                    source='craigslist',
                    url=url,
                    title=title,
                    price=price,
                    bedrooms=bedrooms,
                    bathrooms=bathrooms,
                    square_feet=square_feet,
                    description=description,
                    address=address,
                    neighborhood=neighborhood,
                    city=self.city,
                    posted_date=posted_date,
                    images=images,
                    contact_info=contact_info
                )
        
        except Exception as e:
            self.logger.error(f"Error scraping listing {url}: {e}")
            return None