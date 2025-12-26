#!/usr/bin/env python3
import sys
import signal
import logging
from time import sleep

from .config import config
from .database import Database
from .scraper import ScraperFactory
from .notifier import NotificationManager
from .scheduler import PriceChecker, PriceTrackerScheduler
from .utils import setup_logging

logger = logging.getLogger(__name__)


class PriceTrackerApp:
    """Main application class"""
    
    def __init__(self):
        # Ensure directories exist
        config.ensure_directories()
        
        # Setup logging
        setup_logging(config.log_file, config.log_level)
        logger.info("=" * 60)
        logger.info("Product Price Tracker Starting...")
        logger.info("=" * 60)
        
        # Initialize components
        self.database = Database(config.database_path)
        self.scraper_factory = ScraperFactory(config.get('scraper'))
        self.notification_manager = NotificationManager(config._config)
        
        self.price_checker = PriceChecker(
            config._config,
            self.database,
            self.scraper_factory,
            self.notification_manager
        )
        
        self.scheduler = PriceTrackerScheduler(config._config, self.price_checker)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.running = False
    
    def start(self):
        """Start the application"""
        try:
            logger.info("Initializing price tracker...")
            
            # Show statistics
            stats = self.database.get_statistics()
            logger.info(f"Active products: {stats['active_products']}")
            logger.info(f"Total products: {stats['total_products']}")
            logger.info(f"Price records: {stats['price_records']}")
            
            # Start scheduler
            self.scheduler.start()
            self.running = True
            
            logger.info("Price tracker is now running. Press Ctrl+C to stop.")
            
            # Keep the application running
            while self.running:
                sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            self.stop()
        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)
            self.stop()
            sys.exit(1)
    
    def stop(self):
        """Stop the application"""
        if not self.running:
            return
        
        logger.info("Shutting down price tracker...")
        self.running = False
        
        try:
            self.scheduler.stop()
            logger.info("Scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
        
        logger.info("Price tracker stopped successfully")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}")
        self.stop()
        sys.exit(0)
    
    def run_check_now(self):
        """Run a single price check and exit"""
        logger.info("Running one-time price check...")
        
        stats = self.database.get_statistics()
        logger.info(f"Checking {stats['active_products']} active products")
        
        self.price_checker.check_all_products()
        
        logger.info("Price check completed")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Product Price Tracker - Monitor prices and get alerts'
    )
    parser.add_argument(
        '--check-now',
        action='store_true',
        help='Run price check once and exit (no scheduler)'
    )
    parser.add_argument(
        '--version',
        action='version',
        version='Product Price Tracker v1.0.0'
    )
    
    args = parser.parse_args()
    
    app = PriceTrackerApp()
    
    if args.check_now:
        app.run_check_now()
    else:
        app.start()


if __name__ == '__main__':
    main()