#!/usr/bin/env python3
"""
Verify and fix the Product Price Tracker project setup
Enhanced version with auto-creation of missing files/directories
"""

import os
import sys
from pathlib import Path

def check_file(path: str, description: str) -> bool:
    """Check if a file exists"""
    if Path(path).exists():
        print(f"✓ {description}: {path}")
        return True
    else:
        print(f"✗ MISSING {description}: {path}")
        return False

def create_file(path: str, description: str, content: str = "") -> None:
    """Create a file with optional content"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Created {description}: {path}")

def check_directory(path: str) -> bool:
    """Check if directory exists, create if not"""
    path_obj = Path(path)
    if path_obj.exists():
        print(f"✓ Directory exists: {path}")
        return True
    else:
        print(f"✗ Creating directory: {path}")
        path_obj.mkdir(parents=True, exist_ok=True)
        return True

def verify_python_files() -> bool:
    """Verify all required Python source files exist and create minimal stubs if missing"""
    print("\n=== Checking Python Source Files ===")

    required_files = {
        'src/__init__.py': ('Package init', '''"""
Product Price Tracker
"""
__version__ = "1.0.0"
__author__ = "Price Tracker Team"

__all__ = [
    'config', 'models', 'utils', 'database', 'scheduler',
    'main', 'cli', 'ScraperFactory', 'NotificationManager'
]
'''),

        'src/config.py': ('Configuration loader', '# Configuration loading will be implemented here\n'),
        'src/models.py': ('Data models', '''from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ScraperResult(BaseModel):
    success: bool = True
    name: Optional[str] = None
    price: Optional[float] = None
    error: Optional[str] = None
'''),
        'src/utils.py': ('Utility functions', '# Shared utilities like logging setup and formatting\n'),
        'src/database.py': ('Database manager', '# SQLite database operations\n'),
        'src/scheduler.py': ('Scheduler', '# APScheduler integration for periodic checks\n'),
        'src/main.py': ('Main application', '# Entry point for running the tracker\n'),
        'src/cli.py': ('CLI interface', '# Command-line interface for managing products\n'),

        'src/scraper/__init__.py': ('Scraper package init', 'from .base_scraper import BaseScraper\nfrom .amazon_scraper import AmazonScraper\nfrom .flipkart_scraper import FlipkartScraper\n'),
        'src/scraper/base_scraper.py': ('Base scraper', '# Abstract base class for all scrapers\n'),
        'src/scraper/amazon_scraper.py': ('Amazon scraper', '# Amazon.in specific scraper\n'),
        'src/scraper/flipkart_scraper.py': ('Flipkart scraper', '# Flipkart.com specific scraper\n'),

        'src/notifier/__init__.py': ('Notifier package init', '''from .email_notifier import EmailNotifier
from .telegram_notifier import TelegramNotifier
from .push_notifier import PushbulletNotifier
'''),
        'src/notifier/email_notifier.py': ('Email notifier', '# SMTP email alerts\n'),
        'src/notifier/telegram_notifier.py': ('Telegram notifier', '# Telegram bot alerts\n'),
        'src/notifier/push_notifier.py': ('Push notifier', '# Pushbullet notifications\n'),
    }

    all_exist = True
    for file_path, (desc, stub_content) in required_files.items():
        if not check_file(file_path, desc):
            create_file(file_path, desc, stub_content)
            all_exist = False

    return all_exist

def verify_config_files() -> bool:
    """Verify config files exist and create templates if needed"""
    print("\n=== Checking Configuration Files ===")

    all_ok = True

    # config.yaml
    if not check_file('config.yaml', 'Main configuration'):
        config_content = """# Product Price Tracker Configuration

database:
  path: data/products.db

logging:
  level: INFO
  log_file: logs/app.log

scheduler:
  check_interval_hours: 6

scraper:
  request_timeout: 30
  max_retries: 3
  rate_limit_delay: 2

alerts:
  price_drop_threshold_percent: 5

email:
  enabled: false
telegram:
  enabled: false
pushbullet:
  enabled: false
"""
        create_file('config.yaml', 'Main configuration', config_content)
        all_ok = False

    # .env
    if not check_file('.env', 'Environment variables'):
        env_content = """EMAIL_SENDER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
PUSHBULLET_API_KEY=
"""
        create_file('.env', 'Environment variables', env_content)
        print("   ℹ Please edit .env with your actual credentials")
        all_ok = False

    # .gitignore
    if not check_file('.gitignore', 'Git ignore file'):
        gitignore_content = """venv/
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
env/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Database and logs
data/products.db
logs/

# Config with secrets
.env
config.yaml
"""
        create_file('.gitignore', 'Git ignore file', gitignore_content)

    return all_ok

def verify_directories() -> bool:
    """Ensure all required directories exist"""
    print("\n=== Checking Directories ===")

    required_dirs = [
        'data',
        'data/price_history',
        'logs',
        'tests',
        'optional_web_dashboard',
        'optional_web_dashboard/pages',  # For future multi-page Streamlit
    ]

    for dir_path in required_dirs:
        check_directory(dir_path)

    return True

def verify_imports() -> bool:
    """Test critical module imports"""
    print("\n=== Testing Key Module Imports ===")

    import_tests = [
        ('src.config', 'Configuration module'),
        ('src.models', 'Data models'),
        ('src.utils', 'Utilities'),
        ('src.scraper', 'Scraper package'),
        ('src.notifier', 'Notifier package'),
    ]

    all_passed = True
    original_path = sys.path.copy()
    sys.path.insert(0, os.getcwd())

    for module_name, desc in import_tests:
        try:
            __import__(module_name)
            print(f"✓ Import successful: {desc}")
        except Exception as e:
            print(f"✗ Import failed: {desc}")
            print(f"   Error: {type(e).__name__}: {e}")
            all_passed = False

    sys.path = original_path
    return all_passed

def main() -> bool:
    print("=" * 70)
    print("    Product Price Tracker - Setup Verification & Auto-Fix")
    print("=" * 70)

    # Ensure we're running from project root
    os.chdir(Path(__file__).parent)

    # Run all checks
    files_ok = verify_python_files()
    config_ok = verify_config_files()
    dirs_ok = verify_directories()
    imports_ok = verify_imports()

    print("\n" + "=" * 70)

    if files_ok and config_ok and dirs_ok and imports_ok:
        print("✅ ALL CHECKS PASSED! Your project is ready to run.")
        print("=" * 70)
        print("\nNext steps:")
        print("   • Edit config.yaml and .env with your preferences/credentials")
        print("   • Install dependencies: pip install -r requirements.txt")
        print("   • Test CLI: python -m src.cli stats")
        print("   • Run one-time check: python -m src.main --check-now")
        print("   • Start monitoring: python -m src.main")
        print("   • Launch dashboard: streamlit run optional_web_dashboard/app.py")
        return True
    else:
        print("⚠ Setup completed with auto-fixes applied.")
        print("   Some files were created automatically.")
        print("\nPlease:")
        print("   • Review and customize the newly created files")
        print("   • Fill in your credentials in .env and config.yaml")
        print("   • Run this script again to verify everything is perfect")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)