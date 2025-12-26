from datetime import datetime
from typing import Optional
from pydantic import BaseModel, HttpUrl, Field


class ScraperResult(BaseModel):
    success: bool = True
    name: Optional[str] = None
    price: Optional[float] = None
    discount: Optional[float] = None
    available: bool = True
    error: Optional[str] = None


class Product(BaseModel):
    id: Optional[int] = None
    name: str
    url: HttpUrl
    platform: str = "unknown"
    target_price: Optional[float] = None
    current_price: Optional[float] = None
    active: bool = True
    date_added: datetime = Field(default_factory=datetime.utcnow)
    last_checked: Optional[datetime] = None


class PriceHistory(BaseModel):
    id: Optional[int] = None
    product_id: int
    price: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PriceAlert(BaseModel):
    """Model for alerts generated when price conditions are met"""
    product: Product
    old_price: float
    new_price: float
    price_change_percent: float
    alert_type: str  # 'price_drop', 'price_increase', 'target_reached'
    timestamp: datetime = Field(default_factory=datetime.utcnow)