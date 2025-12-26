import logging
from bs4 import BeautifulSoup
from typing import Optional
from .base_scraper import BaseScraper
from ..models import ScraperResult
from ..utils import add_random_delay

logger = logging.getLogger(__name__)


class FlipkartScraper(BaseScraper):
    """Scraper for Flipkart product pages"""

    def scrape(self, url: str) -> ScraperResult:
        import requests
        from ..utils import get_flipkart_headers

        headers = get_flipkart_headers()
        try:
            response = requests.get(url, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")

            name = self.extract_name(soup)
            price = self.extract_price(soup)
            discount = self.extract_discount(soup)
            available = self.check_availability(soup)

            self.apply_rate_limit()
            add_random_delay()

            if price is None:
                return ScraperResult(success=False, error="Price not found")

            return ScraperResult(
                success=True,
                name=name,
                price=price,
                discount=discount,
                available=available
            )

        except Exception as e:
            logger.error(f"Flipkart scrape error for {url}: {e}")
            return ScraperResult(success=False, error=str(e))

    def extract_price(self, soup) -> Optional[float]:
        # Common Flipkart price selectors
        selectors = [
            "div._30jeq3._16Jk6d",           # Most common current price
            "div._25b18c div._30jeq3",
            "div.Nx9bqj._2b_WnN",
            "div.CXH8kl div._30jeq3",
            "div._1p3EBf div._30jeq3",
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                price_text = elem.get_text(strip=True)
                return self.clean_price(price_text)
        return None

    def extract_name(self, soup) -> Optional[str]:
        name_elem = soup.select_one("span.B_NuCI") or soup.select_one("h1._3V4x5e span")
        if name_elem:
            return name_elem.get_text(strip=True)
        title = soup.find("title")
        return title.get_text(stuncate=True).split("|")[0].strip() if title else None

    def extract_discount(self, soup) -> Optional[float]:
        discount_elem = soup.select_one("div._3Ay6Sb span")
        if discount_elem:
            text = discount_elem.get_text(strip=True)
            import re
            match = re.search(r'(\d+)%', text)
            if match:
                return float(match.group(1))
        return None

    def check_availability(self, soup) -> bool:
        out_of_stock = soup.select_one("div._1dVbwF:contains('Sold Out')") or \
                       soup.select_one("._2JC05C:contains('Out of stock')")
        return out_of_stock is None