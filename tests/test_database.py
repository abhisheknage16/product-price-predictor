import pytest
from datetime import datetime
from src.database import Database
from src.models import Product

@pytest.fixture
def temp_db(tmp_path):
    db_path = tmp_path / "test.db"
    return Database(str(db_path))

def test_add_and_get_product(temp_db):
    product = Product(
        name="Test Phone",
        url="https://example.com/product/123",
        platform="amazon",
        target_price=10000.0
    )
    product_id = temp_db.add_product(product)
    assert product_id > 0

    retrieved = temp_db.get_product_by_id(product_id)
    assert retrieved.name == "Test Phone"
    assert retrieved.url == "https://example.com/product/123"

def test_get_statistics(temp_db):
    stats = temp_db.get_statistics()
    assert stats['total_products'] == 0
    assert stats['active_products'] == 0
    assert stats['price_records'] == 0