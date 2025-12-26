import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.notifier import NotificationManager, EmailNotifier
from src.models import Product, PriceAlert


@pytest.fixture
def test_product():
    """Create a test product"""
    return Product(
        id=1,
        name="Test Product",
        url="https://amazon.in/test",
        platform="amazon",
        current_price=999.99,
        target_price=800.0
    )


@pytest.fixture
def test_alert(test_product):
    """Create a test alert"""
    return PriceAlert(
        product=test_product,
        old_price=1200.0,
        new_price=999.99,
        price_change_percent=-16.67,
        alert_type='price_drop'
    )


def test_email_notifier_disabled():
    """Test email notifier with incomplete config"""
    config = {
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        # Missing other required fields
    }
    
    notifier = EmailNotifier(config)
    assert notifier.enabled is False


def test_email_notifier_enabled():
    """Test email notifier with complete config"""
    config = {
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        'sender_email': 'test@example.com',
        'sender_password': 'password',
        'recipient_emails': ['recipient@example.com']
    }
    
    notifier = EmailNotifier(config)
    assert notifier.enabled is True


@patch('smtplib.SMTP')
def test_email_notifier_send_alert(mock_smtp, test_alert):
    """Test sending email alert"""
    config = {
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        'sender_email': 'test@example.com',
        'sender_password': 'password',
        'recipient_emails': ['recipient@example.com'],
        'subject_prefix': '[Test]'
    }
    
    notifier = EmailNotifier(config)
    
    # Mock SMTP
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server
    
    result = notifier.send_alert(test_alert)
    
    assert result is True
    mock_server.send_message.assert_called_once()


def test_notification_manager_no_notifiers():
    """Test notification manager with no enabled notifiers"""
    config = {
        'email': {'enabled': False},
        'telegram': {'enabled': False},
        'pushbullet': {'enabled': False}
    }
    
    manager = NotificationManager(config)
    assert len(manager.notifiers) == 0


def test_notification_manager_send_alert(test_alert):
    """Test notification manager sending alerts"""
    # Create a mock notifier
    mock_notifier = Mock()
    mock_notifier.send_alert.return_value = True
    
    config = {
        'email': {'enabled': False},
        'telegram': {'enabled': False},
        'pushbullet': {'enabled': False}
    }
    
    manager = NotificationManager(config)
    manager.notifiers = [mock_notifier]
    
    result = manager.send_alert(test_alert)
    
    assert result is True
    mock_notifier.send_alert.assert_called_once_with(test_alert)


if __name__ == '__main__':
    pytest.main([__file__])