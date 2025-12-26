import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List
from datetime import datetime

from ..models import PriceAlert
from ..utils import format_currency, format_percentage

logger = logging.getLogger(__name__)


class EmailNotifier:
    """Email notification sender"""
    
    def __init__(self, config: dict):
        self.smtp_server = config.get('smtp_server')
        self.smtp_port = config.get('smtp_port')
        self.sender_email = config.get('sender_email')
        self.sender_password = config.get('sender_password')
        self.recipient_emails = config.get('recipient_emails', [])
        self.subject_prefix = config.get('subject_prefix', '[Price Alert]')
        
        if not all([self.smtp_server, self.smtp_port, self.sender_email, 
                   self.sender_password, self.recipient_emails]):
            logger.warning("Email configuration incomplete. Email notifications disabled.")
            self.enabled = False
        else:
            self.enabled = True
    
    def send_alert(self, alert: PriceAlert) -> bool:
        """Send price alert via email"""
        if not self.enabled:
            logger.warning("Email notifier not properly configured")
            return False
        
        try:
            subject = self._create_subject(alert)
            body = self._create_body(alert)
            
            return self._send_email(subject, body)
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False
    
    def send_batch_alerts(self, alerts: List[PriceAlert]) -> bool:
        """Send multiple alerts in a single email"""
        if not self.enabled or not alerts:
            return False
        
        try:
            subject = f"{self.subject_prefix} {len(alerts)} Price Updates"
            body = self._create_batch_body(alerts)
            
            return self._send_email(subject, body)
            
        except Exception as e:
            logger.error(f"Failed to send batch email alerts: {e}")
            return False
    
    def _send_email(self, subject: str, body: str) -> bool:
        """Send email using SMTP"""
        try:
            message = MIMEMultipart('alternative')
            message['From'] = self.sender_email
            message['To'] = ', '.join(self.recipient_emails)
            message['Subject'] = subject
            
            # Create HTML and plain text versions
            html_part = MIMEText(body, 'html')
            message.attach(html_part)
            
            # Connect and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(message)
            
            logger.info(f"Email sent successfully to {len(self.recipient_emails)} recipients")
            return True
            
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _create_subject(self, alert: PriceAlert) -> str:
        """Create email subject line"""
        product_name = alert.product.name[:50] if alert.product.name else "Product"
        
        if alert.alert_type == 'price_drop':
            return f"{self.subject_prefix} Price Drop! {product_name}"
        elif alert.alert_type == 'target_reached':
            return f"{self.subject_prefix} Target Price Reached! {product_name}"
        else:
            return f"{self.subject_prefix} Price Update: {product_name}"
    
    def _create_body(self, alert: PriceAlert) -> str:
        """Create HTML email body"""
        product = alert.product
        
        # Determine alert color
        if alert.alert_type == 'price_drop' or alert.alert_type == 'target_reached':
            alert_color = '#28a745'
            alert_emoji = '🎉'
        else:
            alert_color = '#dc3545'
            alert_emoji = '⚠️'
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: {alert_color}; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                .content {{ background-color: #f9f9f9; padding: 20px; border: 1px solid #ddd; border-radius: 0 0 5px 5px; }}
                .price {{ font-size: 28px; font-weight: bold; color: {alert_color}; margin: 10px 0; }}
                .change {{ font-size: 18px; margin: 10px 0; }}
                .product-name {{ font-size: 18px; font-weight: bold; margin: 15px 0; }}
                .button {{ display: inline-block; padding: 12px 24px; background-color: {alert_color}; color: white; text-decoration: none; border-radius: 5px; margin: 15px 0; }}
                .footer {{ text-align: center; margin-top: 20px; color: #777; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{alert_emoji} Price Alert</h1>
                </div>
                <div class="content">
                    <div class="product-name">{product.name or 'Product'}</div>
                    
                    <div class="price">
                        New Price: {format_currency(alert.new_price)}
                    </div>
                    
                    {f'<div class="change">Previous Price: {format_currency(alert.old_price)}</div>' if alert.old_price else ''}
                    
                    <div class="change">
                        Change: {format_percentage(alert.price_change_percent)}
                    </div>
                    
                    {f'<div>Target Price: {format_currency(product.target_price)}</div>' if product.target_price else ''}
                    
                    <div style="margin-top: 15px;">
                        <strong>Platform:</strong> {product.platform.title()}
                    </div>
                    
                    <div style="margin-top: 15px;">
                        <a href="{product.url}" class="button">View Product</a>
                    </div>
                    
                    <div style="margin-top: 20px; color: #666; font-size: 12px;">
                        Alert triggered at: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
                    </div>
                </div>
                <div class="footer">
                    <p>You're receiving this because you're tracking this product.</p>
                    <p>Product Price Tracker</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _create_batch_body(self, alerts: List[PriceAlert]) -> str:
        """Create HTML email body for multiple alerts"""
        alerts_html = ""
        
        for alert in alerts:
            product = alert.product
            alert_color = '#28a745' if alert.price_change_percent < 0 else '#dc3545'
            
            alerts_html += f"""
            <div style="background-color: white; padding: 15px; margin: 10px 0; border-left: 4px solid {alert_color}; border-radius: 5px;">
                <div style="font-weight: bold; font-size: 16px;">{product.name or 'Product'}</div>
                <div style="font-size: 24px; color: {alert_color}; margin: 10px 0;">
                    {format_currency(alert.new_price)}
                </div>
                <div>Change: {format_percentage(alert.price_change_percent)}</div>
                <div style="margin-top: 10px;">
                    <a href="{product.url}" style="color: {alert_color}; text-decoration: none;">View Product →</a>
                </div>
            </div>
            """
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: #007bff; color: white; padding: 20px; text-align: center; border-radius: 5px; }}
                .content {{ padding: 20px; background-color: #f9f9f9; }}
                .footer {{ text-align: center; margin-top: 20px; color: #777; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📊 Price Updates Summary</h1>
                    <p>{len(alerts)} products have price changes</p>
                </div>
                <div class="content">
                    {alerts_html}
                </div>
                <div class="footer">
                    <p>Product Price Tracker - {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html