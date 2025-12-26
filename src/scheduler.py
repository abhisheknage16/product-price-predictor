import logging
from datetime import datetime
from typing import List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .database import Database
from .scraper import ScraperFactory
from .notifier import NotificationManager
from .models import Product, PriceAlert
from .utils import calculate_price_change_percent

logger = logging.getLogger(__name__)


class PriceChecker:
    """Handles price checking and alert generation"""
    
    def __init__(self, config: dict, database: Database,
                 scraper_factory: ScraperFactory,
                 notification_manager: NotificationManager):
        self.config = config
        self.database = database
        self.scraper_factory = scraper_factory
        self.notification_manager = notification_manager
        self.alert_config = config.get('alerts', {})
    
    def check_all_products(self):
        """Check prices for all active products"""
        logger.info("Starting price check for all products...")
        
        products = self.database.get_all_products(active_only=True)
        if not products:
            logger.info("No active products to check")
            return
        
        logger.info(f"Checking {len(products)} products")
        
        alerts = []
        success_count = 0
        
        for product in products:
            try:
                alert = self.check_product(product)
                if alert:
                    alerts.append(alert)
                success_count += 1
            except Exception as e:
                logger.error(f"Error checking product {product.id}: {e}", exc_info=True)
        
        logger.info(f"Price check completed: {success_count}/{len(products)} successful, {len(alerts)} alerts")
        
        # Send alerts
        if alerts:
            self._send_alerts(alerts)
    
    def check_product(self, product: Product) -> Optional[PriceAlert]:
        """Check price for a single product"""
        logger.info(f"Checking product: {product.name} (ID: {product.id})")
        
        # Scrape current price
        result = self.scraper_factory.scrape_url(str(product.url))
        
        if not result.success or result.price is None:
            logger.warning(f"Failed to scrape product {product.id}: {result.error or 'No price found'}")
            return None
        
        current_price = result.price
        
        # Get old price (latest from history or current_price fallback)
        old_price = self.database.get_latest_price(product.id) or product.current_price
        
        # Save price history (this also updates product.current_price in your DB)
        self.database.add_price_history(product.id, current_price)
        
        # Check for alerts
        alert = self._check_alert_conditions(product, old_price, current_price)
        
        return alert
    
    def _check_alert_conditions(self, product: Product,
                                old_price: Optional[float],
                                new_price: float) -> Optional[PriceAlert]:
        """Check if price change warrants an alert"""
        if old_price is None:
            logger.info(f"First price recorded for product {product.id}: ₹{new_price}")
            return None
        
        change_percent = calculate_price_change_percent(old_price, new_price)
        
        # Price drop
        drop_threshold = self.alert_config.get('price_drop_threshold_percent', 5)
        if change_percent <= -drop_threshold:
            logger.info(f"Price drop detected ({change_percent:.2f}%): ₹{old_price} → ₹{new_price}")
            return PriceAlert(
                product=product,
                old_price=old_price,
                new_price=new_price,
                price_change_percent=change_percent,
                alert_type='price_drop'
            )
        
        # Price increase
        increase_threshold = self.alert_config.get('price_increase_threshold_percent', 10)
        if change_percent >= increase_threshold:
            logger.info(f"Price increase detected ({change_percent:.2f}%): ₹{old_price} → ₹{new_price}")
            return PriceAlert(
                product=product,
                old_price=old_price,
                new_price=new_price,
                price_change_percent=change_percent,
                alert_type='price_increase'
            )
        
        # Target reached
        if product.target_price and new_price <= product.target_price and (old_price or 0) > product.target_price:
            logger.info(f"Target price reached: ₹{new_price} ≤ ₹{product.target_price}")
            return PriceAlert(
                product=product,
                old_price=old_price or 0,
                new_price=new_price,
                price_change_percent=change_percent,
                alert_type='target_reached'
            )
        
        return None
    
    def _send_alerts(self, alerts: List[PriceAlert]):
        """Send price alerts via configured channels"""
        if not alerts:
            return
        
        logger.info(f"Sending {len(alerts)} alerts")
        
        if len(alerts) > 1:
            self.notification_manager.send_batch_alerts(alerts)
        else:
            self.notification_manager.send_alert(alerts[0])


class PriceTrackerScheduler:
    """Scheduler for periodic price checking"""
    
    def __init__(self, config: dict, price_checker: PriceChecker):
        self.config = config
        self.price_checker = price_checker
        self.scheduler = BackgroundScheduler()
        self.is_running = False
    
    def start(self):
        """Start the scheduler"""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        interval_hours = self.config.get('scheduler', {}).get('check_interval_hours', 6)
        
        self.scheduler.add_job(
            self.price_checker.check_all_products,
            trigger=IntervalTrigger(hours=interval_hours),
            id='price_check_job',
            name='Check product prices',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.is_running = True
        
        logger.info(f"Scheduler started. Will check prices every {interval_hours} hours")
        
        # Initial check
        self.price_checker.check_all_products()
    
    def stop(self):
        """Stop the scheduler"""
        if not self.is_running:
            return
        
        self.scheduler.shutdown()
        self.is_running = False
        logger.info("Scheduler stopped")
    
    def run_now(self):
        """Manually trigger a price check"""
        logger.info("Manual price check triggered")
        self.price_checker.check_all_products()