import os
import yaml
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv


class Config:
    """Configuration loader and manager"""
    
    def __init__(self, config_path: str = "config.yaml"):
        load_dotenv()
        self.config_path = Path(config_path)
        self._config = self._load_config()
        self._override_with_env()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _override_with_env(self):
        """Override config values with environment variables"""
        # Email settings
        if os.getenv('EMAIL_SENDER'):
            self._config['email']['sender_email'] = os.getenv('EMAIL_SENDER')
        if os.getenv('EMAIL_PASSWORD'):
            self._config['email']['sender_password'] = os.getenv('EMAIL_PASSWORD')
        
        # Telegram settings
        if os.getenv('TELEGRAM_BOT_TOKEN'):
            self._config['telegram']['bot_token'] = os.getenv('TELEGRAM_BOT_TOKEN')
        if os.getenv('TELEGRAM_CHAT_ID'):
            self._config['telegram']['chat_id'] = os.getenv('TELEGRAM_CHAT_ID')
        
        # Pushbullet settings
        if os.getenv('PUSHBULLET_API_KEY'):
            self._config['pushbullet']['api_key'] = os.getenv('PUSHBULLET_API_KEY')
    
    def get(self, key: str, default=None):
        """Get config value using dot notation (e.g., 'database.path')"""
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        
        return value if value is not None else default
    
    @property
    def database_path(self) -> str:
        return self.get('database.path', 'data/products.db')
    
    @property
    def scraper_config(self):
        return self.get('scraper', {})
    
    @property
    def check_interval_hours(self) -> int:
        return self.get('scheduler.check_interval_hours', 6)
    
    @property
    def log_level(self) -> str:
        return self.get('logging.level', 'INFO')
    
    @property
    def log_file(self) -> str:
        return self.get('logging.log_file', 'logs/app.log')
    
    @property
    def email_enabled(self) -> bool:
        return self.get('email.enabled', False)
    
    @property
    def telegram_enabled(self) -> bool:
        return self.get('telegram.enabled', False)
    
    @property
    def pushbullet_enabled(self) -> bool:
        return self.get('pushbullet.enabled', False)
    
    def ensure_directories(self):
        """Create necessary directories if they don't exist"""
        directories = [
            Path(self.database_path).parent,
            Path(self.get('database.backup_path', 'data/price_history')),
            Path(self.log_file).parent
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


# Global config instance
try:
    config = Config()
except FileNotFoundError:
    # If config.yaml doesn't exist, create a default one
    import os
    if not os.path.exists('config.yaml'):
        print("Warning: config.yaml not found. Please create it from the provided template.")
        # Create a minimal config object that won't crash
        class MinimalConfig:
            database_path = "data/products.db"
            check_interval_hours = 6
            log_level = "INFO"
            log_file = "logs/app.log"
            email_enabled = False
            telegram_enabled = False
            pushbullet_enabled = False
            _config = {}
            
            def get(self, key, default=None):
                return default
            
            def ensure_directories(self):
                import pathlib
                pathlib.Path("data").mkdir(exist_ok=True)
                pathlib.Path("logs").mkdir(exist_ok=True)
        
        config = MinimalConfig()
    else:
        raise