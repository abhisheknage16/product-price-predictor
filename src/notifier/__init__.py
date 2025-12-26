import logging
from typing import List

from .email_notifier import EmailNotifier
from .telegram_notifier import TelegramNotifier
from .push_notifier import PushbulletNotifier  # renamed class to PushbulletNotifier
from ..models import PriceAlert

logger = logging.getLogger(__name__)


class NotificationManager:
    """Manages all notification channels"""
    
    def __init__(self, config: dict):
        self.notifiers = []
        
        email_config = config.get('email', {})
        if email_config.get('enabled'):
            email_notifier = EmailNotifier(email_config)
            if email_notifier.enabled:
                self.notifiers.append(email_notifier)
                logger.info("Email notifier enabled")
        
        telegram_config = config.get('telegram', {})
        if telegram_config.get('enabled'):
            telegram_notifier = TelegramNotifier(telegram_config)
            if telegram_notifier.enabled:
                self.notifiers.append(telegram_notifier)
                logger.info("Telegram notifier enabled")
        
        pushbullet_config = config.get('pushbullet', {})
        if pushbullet_config.get('enabled'):
            push_notifier = PushbulletNotifier(pushbullet_config)
            if push_notifier.enabled:
                self.notifiers.append(push_notifier)
                logger.info("Pushbullet notifier enabled")
        
        if not self.notifiers:
            logger.warning("No notification channels enabled!")

    def send_alert(self, alert: PriceAlert) -> bool:
        success = False
        for notifier in self.notifiers:
            try:
                if notifier.send_alert(alert):
                    success = True
            except Exception as e:
                logger.error(f"{notifier.__class__.__name__} failed: {e}")
        return success
    
    def send_batch_alerts(self, alerts: List[PriceAlert]) -> bool:
        success = False
        for notifier in self.notifiers:
            try:
                if notifier.send_batch_alerts(alerts):
                    success = True
            except Exception as e:
                logger.error(f"{notifier.__class__.__name__} batch failed: {e}")
        return success


__all__ = [
    'EmailNotifier',
    'TelegramNotifier',
    'PushbulletNotifier',
    'NotificationManager',
]