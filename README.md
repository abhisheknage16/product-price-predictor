# 🛍️ Product Price Tracker

A comprehensive Python application to monitor product prices across multiple e-commerce platforms and receive instant alerts when prices change.

## ✨ Features

- **Multi-Platform Support**: Amazon, Flipkart, and easily extensible to other platforms
- **Automated Monitoring**: Scheduled price checks at configurable intervals
- **Smart Alerts**: Get notified via Email, Telegram, or Pushbullet when:
  - Price drops below a threshold
  - Price reaches your target
  - Price increases significantly
- **Price History**: Track and visualize price changes over time
- **Command-Line Interface**: Easy product management
- **Web Dashboard**: Optional Streamlit-based UI (bonus feature)
- **Robust Scraping**: Handles dynamic content and rate limiting
- **Database Storage**: SQLite for efficient data management

## 📋 Requirements

- Python 3.8+
- Internet connection
- Email account (for email notifications)
- Optional: Telegram Bot Token, Pushbullet API key

## 🚀 Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/product-price-tracker.git
cd product-price-tracker
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure the application:**
```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
```env
EMAIL_SENDER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
TELEGRAM_BOT_TOKEN=your-bot-token  # Optional
TELEGRAM_CHAT_ID=your-chat-id      # Optional
PUSHBULLET_API_KEY=your-api-key    # Optional
```

5. **Edit config.yaml** (optional):
```yaml
scheduler:
  check_interval_hours: 6  # Adjust checking frequency

alerts:
  price_drop_threshold_percent: 5   # Alert threshold
  
email:
  recipient_emails:
    - your-email@example.com  # Add recipients
```

## 📖 Usage

### Starting the Tracker

Start the automated price tracker:
```bash
python -m src.main
```

Run a one-time check:
```bash
python -m src.main --check-now
```

### Command-Line Interface

**Add a product:**
```bash
python -m src.cli add "https://www.amazon.in/product-url" -n "Product Name" -t 15000
```

**List all products:**
```bash
python -m src.cli list
```

**Show product details:**
```bash
python -m src.cli show 1
```

**Update product:**
```bash
python -m src.cli update 1 -n "New Name" -t 12000
```

**Delete product:**
```bash
python -m src.cli delete 1
```

**Check price manually:**
```bash
python -m src.cli check 1
```

**Show statistics:**
```bash
python -m src.cli stats
```

### Web Dashboard (Optional)

Launch the Streamlit dashboard:
```bash
streamlit run optional_web_dashboard/app.py
```

## 🔧 Configuration

### Email Setup (Gmail)

1. Enable 2-Factor Authentication
2. Generate an App Password:
   - Go to Google Account → Security → App Passwords
   - Generate password for "Mail"
3. Use this password in `.env`

### Telegram Setup

1. Create a bot with [@BotFather](https://t.me/botfather)
2. Get your chat ID from [@userinfobot](https://t.me/userinfobot)
3. Add credentials to `.env`
4. Enable in `config.yaml`

### Pushbullet Setup

1. Sign up at [Pushbullet](https://www.pushbullet.com)
2. Get API key from Settings
3. Add to `.env`
4. Enable in `config.yaml`

## 📂 Project Structure

```
product-price-tracker/
├── README.md
├── requirements.txt
├── config.yaml
├── .env.example
├── data/
│   ├── products.db
│   └── price_history/
├── logs/
│   └── app.log
├── src/
│   ├── __init__.py
│   ├── main.py              # Application entry point
│   ├── cli.py               # Command-line interface
│   ├── config.py            # Configuration loader
│   ├── database.py          # Database operations
│   ├── models.py            # Data models
│   ├── utils.py             # Utility functions
│   ├── scheduler.py         # Price checking scheduler
│   ├── scraper/
│   │   ├── __init__.py
│   │   ├── base_scraper.py
│   │   ├── amazon_scraper.py
│   │   ├── flipkart_scraper.py
│   │   └── utils.py
│   └── notifier/
│       ├── __init__.py
│       ├── email_notifier.py
│       ├── telegram_notifier.py
│       └── push_notifier.py
├── tests/
│   ├── test_database.py
│   ├── test_scrapers.py
│   └── test_notifier.py
└── optional_web_dashboard/
    └── app.py
```

## 🧪 Testing

Run tests:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=src --cov-report=html
```

## 🛡️ Best Practices

1. **Respect Rate Limits**: Don't set check intervals too low
2. **Use Rotating Headers**: Enabled by default to avoid blocks
3. **Monitor Logs**: Check `logs/app.log` for issues
4. **Backup Database**: Regularly backup `data/products.db`
5. **Keep Credentials Safe**: Never commit `.env` file

## ⚠️ Legal Disclaimer

This tool is for personal use only. Always:
- Respect website Terms of Service
- Use reasonable rate limits
- Don't overload servers
- Check robots.txt

Web scraping may violate terms of service. Use responsibly.

## 🐛 Troubleshooting

**Scraping fails:**
- Check if website structure changed
- Verify internet connection
- Check logs for specific errors
- Try increasing `request_timeout`

**No alerts received:**
- Verify notification settings in `config.yaml`
- Check credentials in `.env`
- Ensure products are active
- Check email spam folder

**Database errors:**
- Ensure write permissions for `data/` directory
- Check disk space
- Backup and recreate if corrupted

## 🔮 Future Enhancements

- [ ] Support for more e-commerce platforms
- [ ] Price prediction using ML
- [ ] Mobile app
- [ ] Browser extension
- [ ] CSV import/export
- [ ] Price comparison charts
- [ ] Discount notifications
- [ ] Wishlist management

## 📄 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📧 Support

For issues and questions:
- Open an issue on GitHub
- Check existing documentation
- Review logs for errors

## 🙏 Acknowledgments

- BeautifulSoup4 for HTML parsing
- APScheduler for task scheduling
- Requests for HTTP operations
- All contributors and users

---

**Happy Price Tracking! 🎉**

Made with ❤️ for smart shoppers