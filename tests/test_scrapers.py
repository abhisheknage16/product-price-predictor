import pytest
import responses
from src.scraper import ScraperFactory
from src.config import config

@pytest.fixture
def scraper_factory():
    scraper_config = config.get('scraper', {})
    return ScraperFactory(scraper_config)

@responses.activate
def test_amazon_scraper(scraper_factory):
    url = "https://www.amazon.in/dp/B0C7R5Y7YW"
    html = """
    <span id="productTitle">Sample Product</span>
    <span class="a-price-whole">12,999<span class="a-price-decimal">.</span></span>
    """
    responses.add(responses.GET, url, body=html, status=200)

    result = scraper_factory.scrape_url(url)
    assert result.success
    assert result.name == "Sample Product"
    assert result.price == 12999.0

@responses.activate
def test_flipkart_scraper(scraper_factory):
    url = "https://www.flipkart.com/sample-product/p/itm123"
    html = """
    <span class="B_NuCI">Sample Flipkart Product</span>
    <div class="_30jeq3 _16Jk6d">₹15,999</div>
    """
    responses.add(responses.GET, url, body=html, status=200)

    result = scraper_factory.scrape_url(url)
    assert result.success
    assert "Sample Flipkart Product" in result.name
    assert result.price == 15999.0