import logging
from typing import Optional
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from ..models import ScraperResult

logger = logging.getLogger(__name__)


class AmazonScraper(BaseScraper):
    """Amazon.in specific scraper using BaseScraper for fetching"""

    def scrape(self, url: str) -> ScraperResult:
        logger.info(f"Scraping Amazon URL: {url}")

        html = self.fetch_page(url)
        if not html:
            return ScraperResult(success=False, error="Failed to fetch page content")

        soup = self.parse_html(html)

        name = self.extract_name(soup)
        price = self.extract_price(soup)
        discount = self.extract_discount(soup)
        available = self.check_availability(soup)

        success = price is not None and price > 0

        return self.validate_result(ScraperResult(
            success=success,
            name=name,
            price=price,
            discount=discount,
            available=available,
            error="Price not found or page blocked" if not success else None
        ))

    def extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        # Priority: hidden accessible price (most reliable in 2025)
        elem = soup.select_one("span.aok-offscreen")
        if elem:
            price_text = elem.get_text(strip=True)
            price = self.clean_price(price_text)
            if price and price > 0:
                logger.debug(f"Price found with .aok-offscreen: ₹{price}")
                return price

        # Visible price selectors
        price_selectors = [
            "span.a-price-whole",
            "span.a-price-symbol + span.a-price-whole",
            "div.a-section span.a-price-whole",
            "#corePriceDisplay_desktop_feature_div span.a-price-whole",
            "#corePrice_feature_div span.a-price-whole",
            "span.a-price span.a-offscreen",
            "div.a-row.a-size-base.a-color-price span.a-price-whole",
            "span#priceblock_ourprice",
            "span#priceblock_dealprice",
        ]

        for selector in price_selectors:
            elem = soup.select_one(selector)
            if elem:
                price_text = elem.get_text(strip=True)
                price = self.clean_price(price_text)
                if price and price > 0:
                    logger.debug(f"Price found with selector '{selector}': ₹{price}")
                    return price

        logger.warning("No price found with any known selector")
        return None

    def extract_name(self, soup: BeautifulSoup) -> Optional[str]:
        name_elem = soup.select_one("#productTitle")
        if name_elem:
            name = name_elem.get_text(strip=True)
            if name:
                return name

        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True)
            if "Amazon.in" in title:
                title = title.split(" - Amazon.in")[0].strip()
            return title

        return None

    def extract_discount(self, soup: BeautifulSoup) -> Optional[float]:
        discount_elem = soup.select_one("span.savingsPercentage") or soup.select_one("span.a-color-price")
        if discount_elem:
            text = discount_elem.get_text(strip=True)
            import re
            match = re.search(r'(\d+)%', text)
            if match:
                return float(match.group(1))
        return None

    def check_availability(self, soup: BeautifulSoup) -> bool:
        out_of_stock = soup.select_one("#availability span.a-color-state") or \
                       "unavailable" in soup.get_text().lower()
        return out_of_stock is None