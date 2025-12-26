import logging
from typing import Optional

from .base_scraper import BaseScraper
from .amazon_scraper import AmazonScraper
from .flipkart_scraper import FlipkartScraper
from ..models import ScraperResult
from ..utils import get_platform_from_url

logger = logging.getLogger(__name__)


class ScraperFactory:
    """Factory to create appropriate scraper based on URL"""
    
    def __init__(self, config: dict):
        self.config = config
        self._scrapers = {
            'amazon': AmazonScraper,
            'flipkart': FlipkartScraper,
        }
    
    def get_scraper(self, url: str) -> Optional[BaseScraper]:
        """Get appropriate scraper for the URL"""
        platform = get_platform_from_url(url)
        
        scraper_class = self._scrapers.get(platform)
        if scraper_class:
            return scraper_class(self.config)
        
        logger.warning(f"No scraper available for platform: {platform}")
        return None
    
    def scrape_url(self, url: str) -> ScraperResult:
        """Scrape URL using appropriate scraper"""
        scraper = self.get_scraper(url)
        
        if scraper is None:
            platform = get_platform_from_url(url)
            return ScraperResult(
                success=False,
                error=f"Unsupported platform: {platform}"
            )
        
        return scraper.scrape(url)


__all__ = [
    'BaseScraper',
    'AmazonScraper',
    'FlipkartScraper',
    'ScraperFactory',
]