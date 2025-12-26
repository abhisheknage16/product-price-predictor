import logging
from typing import List
from pushbullet import Pushbullet, PushError
from ..models import PriceAlert

logger = logging.getLogger(__name__)


class PushbulletNotifier:
    """Pushbullet notification sender"""

    def __init__(self, config: dict):
        self.api_key = config.get('api_key')

        if not self.api_key:
            logger.warning("Pushbullet API key missing. Disabled.")
            self.enabled = False
            return

        try:
            self.pb = Pushbullet(self.api_key)
            self.enabled = True
        except Exception as e:
            logger.error(f"Failed to initialize Pushbullet: {e}")
            self.enabled = False

    def send_alert(self, alert: PriceAlert) -> bool:
        if not self.enabled:
            return False

        try:
            title = f"Price Alert: {alert.product.name}"
            body = (
                f"New Price: ₹{alert.new_price:.2f}\n"
                f"Change: {alert.price_change_percent:+.2f}%\n"
                f"{alert.product.url}"
            )
            self.pb.push_link(title, alert.product.url, body)
            return True
        except PushError as e:
            logger.error(f"Pushbullet error: {e}")
            return False

    def send_batch_alerts(self, alerts: List[PriceAlert]) -> bool:
        if not self.enabled or not alerts:
            return False

        try:
            title = f"{len(alerts)} Price Updates"
            body = "\n".join([
                f"• {a.product.name}: ₹{a.new_price:.2f} ({a.price_change_percent:+.2f}%)"
                for a in alerts
            ])
            self.pb.push_note(title, body)
            return True
        except PushError as e:
            logger.error(f"Pushbullet batch error: {e}")
            return False