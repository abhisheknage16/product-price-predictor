import random
import logging
from typing import Dict, Optional
from fake_useragent import UserAgent

logger = logging.getLogger(__name__)


def get_headers(rotate: bool = True) -> Dict[str, str]:
    """Get request headers with optional user agent rotation"""
    try:
        ua = UserAgent()
        user_agent = ua.random if rotate else ua.chrome
    except Exception:
        user_agent = (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36'
        )
    
    headers = {
        'User-Agent': user_agent,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0',
    }
    
    return headers


def get_amazon_headers() -> Dict[str, str]:
    """Get Amazon-specific headers"""
    headers = get_headers()
    headers.update({
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-IN,en-US;q=0.9,en;q=0.8',
    })
    return headers


def get_flipkart_headers() -> Dict[str, str]:
    """Get Flipkart-specific headers"""
    headers = get_headers()
    headers.update({
        'X-User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    })
    return headers


def extract_asin_from_url(url: str) -> Optional[str]:
    """Extract ASIN from Amazon URL"""
    import re
    patterns = [
        r'/dp/([A-Z0-9]{10})',
        r'/gp/product/([A-Z0-9]{10})',
        r'ASIN=([A-Z0-9]{10})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None


def extract_flipkart_id(url: str) -> Optional[str]:
    """Extract product ID from Flipkart URL"""
    import re
    match = re.search(r'pid=([A-Z0-9]+)', url)
    if match:
        return match.group(1)
    
    match = re.search(r'/p/([^?]+)', url)
    if match:
        return match.group(1).split('?')[0]
    
    return None


def clean_product_name(name: str) -> str:
    """Clean product name by removing extra whitespace and special characters"""
    if not name:
        return ""
    
    # Remove extra whitespace
    name = ' '.join(name.split())
    
    # Truncate if too long
    max_length = 200
    if len(name) > max_length:
        name = name[:max_length] + "..."
    
    return name.strip()


def is_valid_price(price: Optional[float]) -> bool:
    """Validate if price is reasonable"""
    if price is None:
        return False
    
    # Price should be positive and within reasonable range
    return 0 < price < 10000000  # Max 1 crore INR


def add_random_delay(min_seconds: float = 1.0, max_seconds: float = 3.0):
    """Add random delay to avoid detection"""
    import time
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)