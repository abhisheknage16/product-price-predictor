"""
Product Price Tracker

A comprehensive tool to track product prices across multiple e-commerce platforms
and receive alerts when prices change.
"""

__version__ = '1.0.0'
__author__ = 'Price Tracker Team'

# Don't import everything at package level to avoid circular imports
# Import only when needed in modules

__all__ = [
    'Database',
    'Product',
    'PriceHistory',
    'PriceAlert',
    'ScraperFactory',
    'NotificationManager',
    'PriceChecker',
    'PriceTrackerScheduler',
]