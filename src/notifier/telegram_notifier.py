import logging
from typing import List
from telegram import Bot
from telegram.error import TelegramError
from ..models import PriceAlert
from ..utils import format_alert_message  # Correct
logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Telegram notification sender"""

    def __init__(self, config: dict):
        self.bot_token = config.get('bot_token')
        self.chat_id = config.get('chat_id')

        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram config missing bot_token or chat_id. Disabled.")
            self.enabled = False
            return

        try:
            self.bot = Bot(token=self.bot_token)
            self.enabled = True
        except Exception as e:
            logger.error(f"Failed to initialize Telegram bot: {e}")
            self.enabled = False

    def send_alert(self, alert: PriceAlert) -> bool:
        if not self.enabled:
            return False

        try:
            message = format_alert_message(alert)
            self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='HTML', disable_web_page_preview=True)
            return True
        except TelegramError as e:
            logger.error(f"Telegram send error: {e}")
            return False

    def send_batch_alerts(self, alerts: List[PriceAlert]) -> bool:
        if not self.enabled or not alerts:
            return False

        try:
            message = "<b>🔔 Multiple Price Updates</b>\n\n"
            for alert in alerts:
                message += format_alert_message(alert, include_product_name=True) + "\n\n"
            self.bot.send_message(chat_id=self.chat_id, text=message, parse_mode='HTML')
            return True
        except TelegramError as e:
            logger.error(f"Telegram batch send error: {e}")
            return False