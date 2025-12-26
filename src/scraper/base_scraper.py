from abc import ABC, abstractmethod
import logging
import time
import random
from typing import Optional, Dict

import requests
from bs4 import BeautifulSoup

from ..models import ScraperResult
from ..utils import get_headers, add_random_delay

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all scrapers with retry and fallback support"""

    def __init__(self, config: dict):
        self.config = config
        self.timeout = config.get('request_timeout', 30)
        self.max_retries = config.get('max_retries', 3)
        self.rate_limit_delay = config.get('rate_limit_delay', 2)
        self.use_playwright = config.get('use_playwright', False)

    @abstractmethod
    def scrape(self, url: str) -> ScraperResult:
        """Main scrape method - must be implemented by child classes"""
        pass

    @abstractmethod
    def extract_price(self, soup) -> Optional[float]:
        """Extract price from parsed HTML"""
        pass

    @abstractmethod
    def extract_name(self, soup) -> Optional[str]:
        """Extract product name from parsed HTML"""
        pass

    def extract_discount(self, soup) -> Optional[float]:
        """Extract discount percentage if available (optional override)"""
        return None

    def check_availability(self, soup) -> bool:
        """Check if product is available (optional override)"""
        return True

    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch page HTML with retries and optional Playwright fallback
        Returns HTML content or None on failure
        """
        headers = get_headers(rotate=True)

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(f"Fetching {url} (attempt {attempt}/{self.max_retries})")
                response = requests.get(url, headers=headers, timeout=self.timeout)
                
                if response.status_code == 200:
                    add_random_delay(1, 3)
                    return response.text

                elif response.status_code in (500, 502, 503, 504, 429):
                    wait = self.rate_limit_delay * (2 ** (attempt - 1))  # Exponential backoff
                    logger.warning(f"Server error {response.status_code} on {url}. Retrying in {wait}s...")
                    time.sleep(wait + random.uniform(2, 5))
                    continue

                else:
                    response.raise_for_status()

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout on attempt {attempt} for {url}")
            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error on attempt {attempt} for {url}")
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt}): {e}")

            # Delay before retry
            if attempt < self.max_retries:
                time.sleep(self.rate_limit_delay + random.uniform(3, 8))

        # Final fallback to Playwright if enabled
        if self.use_playwright:
            logger.info(f"Requests failed. Falling back to Playwright for {url}")
            return self._fetch_with_playwright(url)

        logger.error(f"All {self.max_retries} attempts failed for {url}")
        return None

    def _fetch_with_playwright(self, url: str) -> Optional[str]:
        """Fallback to Playwright headless browser"""
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_extra_http_headers(get_headers(rotate=False))
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(3000)  # Wait for dynamic content
                content = page.content()
                browser.close()
                add_random_delay(2, 5)
                return content
        except Exception as e:
            logger.error(f"Playwright fallback failed: {e}")
            return None

    def parse_html(self, html: str) -> BeautifulSoup:
        """Parse HTML with BeautifulSoup"""
        return BeautifulSoup(html, 'lxml')

    def clean_price(self, price_str: str) -> Optional[float]:
        """Clean and convert price string to float"""
        if not price_str:
            return None

        try:
            # Remove currency symbols and common text
            price_str = price_str.replace('₹', '').replace('$', '').replace('€', '')
            price_str = price_str.replace(',', '').replace('Rs.', '').replace('INR', '')
            price_str = price_str.strip()

            import re
            match = re.search(r'\d+\.?\d*', price_str)
            if match:
                return float(match.group())
        except Exception as e:
            logger.warning(f"Failed to parse price '{price_str}': {e}")

        return None

    def apply_rate_limit(self):
        """Apply delay between requests"""
        time.sleep(self.rate_limit_delay)
        add_random_delay(1, 3)

    def validate_result(self, result: ScraperResult) -> ScraperResult:
        """Validate final scraper result"""
        if result.success and result.price is not None:
            if result.price <= 0:
                result.success = False
                result.error = "Invalid price: must be greater than 0"
                logger.warning(f"Invalid price detected: {result.price}")
        return result