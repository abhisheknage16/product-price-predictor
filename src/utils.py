import logging
import random
import re
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path

from fake_useragent import UserAgent

logger = logging.getLogger(__name__)

# --- Header utilities ---
def get_headers(rotate: bool = True) -> Dict[str, str]:
    """Get request headers with optional user agent rotation"""
    try:
        ua = UserAgent()
        user_agent = ua.random if rotate else ua.chrome
    except Exception:
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    return {
        'User-Agent': user_agent,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
    }

def get_flipkart_headers() -> Dict[str, str]:
    headers = get_headers()
    headers.update({
        'Accept-Language': 'en-IN,en;q=0.9',
        'Referer': 'https://www.flipkart.com/',
    })
    return headers

# --- Platform detection ---
def get_platform_from_url(url: str) -> str:
    """Detect e-commerce platform from product URL"""
    url = url.lower()
    if 'amazon.in' in url or 'amzn.in' in url or 'amazon.com' in url:
        return 'amazon'
    elif 'flipkart.com' in url:
        return 'flipkart'
    else:
        return 'unknown'

# --- Formatting helpers ---
def format_currency(amount: Optional[float], currency: str = "₹") -> str:
    if amount is None:
        return "N/A"
    return f"{currency}{amount:,.2f}"

def format_percentage(change: float) -> str:
    if change > 0:
        direction = "🔺"
    elif change < 0:
        direction = "🔻"
    else:
        direction = "➖"
    return f"{direction} {abs(change):.2f}%"

def truncate_string(s: str, length: int = 50) -> str:
    if len(s) > length:
        return s[:length] + '...'
    return s

def calculate_price_change_percent(old: float, new: float) -> float:
    if old == 0:
        return 0.0
    return ((new - old) / old) * 100

# --- Alert message helper ---
def format_alert_message(alert, include_product_name: bool = False) -> str:
    from .models import PriceAlert  # Local import to avoid circular issues
    emoji = "🔥" if alert.alert_type == "price_drop" else "📈" if alert.alert_type == "price_increase" else "🎯"
    msg = f"{emoji} <b>{alert.alert_type.replace('_', ' ').title()}</b>\n"
    if include_product_name:
        msg += f"<b>{alert.product.name}</b>\n"
    msg += (
        f"Old: {format_currency(alert.old_price)}\n"
        f"<b>New: {format_currency(alert.new_price)}</b>\n"
        f"{format_percentage(alert.price_change_percent)}\n"
        f"<a href='{alert.product.url}'>View Product</a>"
    )
    return msg

# --- Logging setup ---
def setup_logging(log_file: str = "logs/app.log", level: str = "INFO"):
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

# --- Random delay to avoid detection ---
def add_random_delay(min_seconds: float = 1.0, max_seconds: float = 3.0):
    import time
    time.sleep(random.uniform(min_seconds, max_seconds))