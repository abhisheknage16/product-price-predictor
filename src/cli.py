import argparse
import sys
import logging
from tabulate import tabulate
from datetime import datetime

from .config import config
from .database import Database
from .models import Product
from .utils import get_platform_from_url, format_currency, truncate_string
from .scraper import ScraperFactory

logger = logging.getLogger(__name__)


class CLI:
    """Command-line interface for price tracker"""
    
    def __init__(self):
        self.database = Database(config.database_path)
        self.scraper_factory = ScraperFactory(config.get('scraper'))
    
    def add_product(self, url: str, name: str = None, target_price: float = None):
        """Add a new product to track"""
        try:
            # Check if product already exists
            existing = self.database.get_product_by_url(url)
            if existing:
                print(f"❌ Product already exists with ID: {existing.id}")
                return
            
            # Determine platform
            platform = get_platform_from_url(url)
            if platform == 'unknown':
                print("⚠️ Warning: Unknown platform. Scraping may not work.")
            
            # If name not provided, try to scrape it
            if not name:
                print("📡 Fetching product information...")
                result = self.scraper_factory.scrape_url(url)
                if result.success and result.name:
                    name = result.name
                    print(f"✓ Found product: {truncate_string(name, 60)}")
                else:
                    name = input("Enter product name: ").strip()
            
            # Create product
            product = Product(
                name=name,
                url=url,
                target_price=target_price,
                platform=platform
            )
            
            product_id = self.database.add_product(product)
            
            print(f"✅ Product added successfully!")
            print(f"   ID: {product_id}")
            print(f"   Name: {name}")
            print(f"   Platform: {platform}")
            if target_price:
                print(f"   Target Price: {format_currency(target_price)}")
            
        except Exception as e:
            print(f"❌ Error adding product: {e}")
            logger.error(f"Failed to add product: {e}", exc_info=True)
    
    def list_products(self, active_only: bool = True):
        """List all tracked products"""
        try:
            products = self.database.get_all_products(active_only=active_only)
            
            if not products:
                print("📦 No products found.")
                return
            
            headers = ['ID', 'Name', 'Platform', 'Current Price', 'Target Price', 'Last Checked']
            rows = []
            
            for product in products:
                rows.append([
                    product.id,
                    truncate_string(product.name or 'N/A', 40),
                    product.platform.title(),
                    format_currency(product.current_price) if product.current_price else 'N/A',
                    format_currency(product.target_price) if product.target_price else 'N/A',
                    product.last_checked.strftime('%Y-%m-%d %H:%M') if product.last_checked else 'Never'
                ])
            
            status = "active" if active_only else "all"
            print(f"\n📦 Tracked Products ({len(products)} {status}):\n")
            print(tabulate(rows, headers=headers, tablefmt='grid'))
            
        except Exception as e:
            print(f"❌ Error listing products: {e}")
            logger.error(f"Failed to list products: {e}", exc_info=True)
    
    def show_product(self, product_id: int):
        """Show detailed information about a product"""
        try:
            product = self.database.get_product_by_id(product_id)
            
            if not product:
                print(f"❌ Product with ID {product_id} not found.")
                return
            
            print(f"\n📦 Product Details (ID: {product_id}):\n")
            print(f"Name: {product.name}")
            print(f"URL: {product.url}")
            print(f"Platform: {product.platform.title()}")
            print(f"Current Price: {format_currency(product.current_price) if product.current_price else 'N/A'}")
            print(f"Target Price: {format_currency(product.target_price) if product.target_price else 'Not set'}")
            print(f"Active: {'Yes' if product.active else 'No'}")
            print(f"Added: {product.date_added.strftime('%Y-%m-%d %H:%M')}")
            print(f"Last Checked: {product.last_checked.strftime('%Y-%m-%d %H:%M') if product.last_checked else 'Never'}")
            
            # Show recent price history
            history = self.database.get_price_history(product_id)
            if history:
                print(f"\n📊 Recent Price History:\n")
                headers = ['Date', 'Price']
                rows = []
                for entry in history[-10:]:  # Last 10 entries
                    rows.append([
                        entry.timestamp.strftime('%Y-%m-%d %H:%M'),
                        format_currency(entry.price)
                    ])
                print(tabulate(rows, headers=headers, tablefmt='simple'))
            else:
                print("\n📊 No price history yet.")
            
        except Exception as e:
            print(f"❌ Error showing product: {e}")
            logger.error(f"Failed to show product {product_id}: {e}", exc_info=True)
    
    def update_product(self, product_id: int, name: str = None, 
                      target_price: float = None, active: bool = None):
        """Update product information"""
        try:
            product = self.database.get_product_by_id(product_id)
            if not product:
                print(f"❌ Product with ID {product_id} not found.")
                return
            
            updates = {}
            if name is not None:
                updates['name'] = name
            if target_price is not None:
                updates['target_price'] = target_price
            if active is not None:
                updates['active'] = active
            
            if not updates:
                print("⚠️ No updates specified.")
                return
            
            success = self.database.update_product(product_id, **updates)
            if success:
                print(f"✅ Product {product_id} updated successfully!")
            else:
                print(f"❌ Failed to update product {product_id}")
            
        except Exception as e:
            print(f"❌ Error updating product: {e}")
            logger.error(f"Failed to update product {product_id}: {e}", exc_info=True)
    
    def delete_product(self, product_id: int, skip_confirm: bool = False):
        """Delete a product"""
        try:
            product = self.database.get_product_by_id(product_id)
            if not product:
                print(f"❌ Product with ID {product_id} not found")
                return

            if not skip_confirm:
                print(f"\nProduct to delete:")
                print(f"  ID: {product.id}")
                print(f"  Name: {truncate_string(product.name, 60)}")
                print(f"  URL: {product.url}")
                confirm = input("\nAre you sure you want to delete this product? (y/N): ").strip().lower()
                if confirm != 'y':
                    print("❌ Deletion cancelled")
                    return

            success = self.database.delete_product(product_id)
            if success:
                print(f"✅ Product ID {product_id} deleted successfully")
            else:
                print(f"❌ Failed to delete product ID {product_id}")
                
        except Exception as e:
            print(f"❌ Error deleting product: {e}")
            logger.error(f"Failed to delete product {product_id}: {e}", exc_info=True)
    
    def check_price(self, product_id: int):
        """Manually check price for a product"""
        try:
            product = self.database.get_product_by_id(product_id)
            if not product:
                print(f"❌ Product with ID {product_id} not found.")
                return
            
            print(f"📡 Checking price for: {product.name}")
            result = self.scraper_factory.scrape_url(str(product.url))
            
            if result.success and result.price:
                print(f"✅ Current Price: {format_currency(result.price)}")
                if result.discount:
                    print(f"💰 Discount: {result.discount}% off")
            else:
                print(f"❌ Failed to fetch price: {result.error or 'Unknown error'}")
                
        except Exception as e:
            print(f"❌ Error checking price: {e}")
            logger.error(f"Failed to check price for {product_id}: {e}", exc_info=True)
    
    def show_stats(self):
        """Show database statistics"""
        try:
            stats = self.database.get_statistics()
            print("\n📊 Statistics:\n")
            print(f"Active Products: {stats['active_products']}")
            print(f"Total Products: {stats['total_products']}")
            print(f"Price Records: {stats['price_records']}")
            
        except Exception as e:
            print(f"❌ Error showing statistics: {e}")
            logger.error(f"Failed to show statistics: {e}", exc_info=True)


def main():
    parser = argparse.ArgumentParser(description='Product Price Tracker CLI')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Add
    add_parser = subparsers.add_parser('add', help='Add a new product')
    add_parser.add_argument('url', help='Product URL')
    add_parser.add_argument('-n', '--name', help='Product name (optional)')
    add_parser.add_argument('-t', '--target', type=float, help='Target price alert')

    # List
    list_parser = subparsers.add_parser('list', help='List all products')
    list_parser.add_argument('-a', '--all', action='store_true', help='Include inactive products')

    # Show
    show_parser = subparsers.add_parser('show', help='Show product details')
    show_parser.add_argument('id', type=int, help='Product ID')

    # Update
    update_parser = subparsers.add_parser('update', help='Update product')
    update_parser.add_argument('id', type=int, help='Product ID')
    update_parser.add_argument('-n', '--name', help='New name')
    update_parser.add_argument('-t', '--target', type=float, help='New target price')
    update_parser.add_argument('--active', type=bool, nargs='?', const=True, help='Set active status')

    # Delete
    delete_parser = subparsers.add_parser('delete', help='Delete a product')
    delete_parser.add_argument('id', type=int, help='Product ID')
    delete_parser.add_argument('-y', '--yes', action='store_true', help='Skip confirmation')

    # Check
    check_parser = subparsers.add_parser('check', help='Check price now')
    check_parser.add_argument('id', type=int, help='Product ID')

    # Stats
    subparsers.add_parser('stats', help='Show statistics')

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    cli = CLI()

    if args.command == 'add':
        cli.add_product(args.url, args.name, args.target)
    elif args.command == 'list':
        cli.list_products(active_only=not args.all)
    elif args.command == 'show':
        cli.show_product(args.id)
    elif args.command == 'update':
        cli.update_product(args.id, args.name, args.target, args.active)
    elif args.command == 'delete':
        cli.delete_product(args.id, args.yes)
    elif args.command == 'check':
        cli.check_price(args.id)
    elif args.command == 'stats':
        cli.show_stats()


if __name__ == '__main__':
    main()