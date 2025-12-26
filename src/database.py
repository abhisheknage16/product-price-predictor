import logging
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, scoped_session
from pathlib import Path

from .models import Product, PriceHistory as PriceHistoryModel

logger = logging.getLogger(__name__)
Base = declarative_base()


class ProductDB(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    url = Column(String, unique=True, nullable=False)
    platform = Column(String, default="unknown")
    target_price = Column(Float)
    current_price = Column(Float)
    active = Column(Boolean, default=True)
    date_added = Column(DateTime, default=datetime.utcnow)

    history = relationship("PriceHistoryDB", back_populates="product", cascade="all, delete-orphan")


class PriceHistoryDB(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    price = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    product = relationship("ProductDB", back_populates="history")


class Database:
    """SQLite database manager using SQLAlchemy"""

    def __init__(self, db_path: str = "data/products.db"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{db_path}", echo=False, future=True)
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine)
        self.Session = scoped_session(self.session_factory)

    def _get_session(self):
        return self.Session()

    # === Product Methods ===

    def get_product_by_url(self, url: str) -> Optional[Product]:
        session = self._get_session()
        try:
            db_product = session.query(ProductDB).filter(ProductDB.url == url).first()
            return self._db_to_model(db_product) if db_product else None
        finally:
            session.close()

    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        session = self._get_session()
        try:
            db_product = session.query(ProductDB).filter(ProductDB.id == product_id).first()
            return self._db_to_model(db_product) if db_product else None
        finally:
            session.close()

    def add_product(self, product: Product) -> int:
        session = self._get_session()
        try:
            db_product = ProductDB(
                name=product.name,
                url=str(product.url),
                platform=product.platform or "unknown",
                target_price=product.target_price,
                current_price=product.current_price,
                active=product.active
            )
            session.add(db_product)
            session.commit()
            session.refresh(db_product)
            return db_product.id
        except Exception as e:
            session.rollback()
            logger.error(f"Error adding product: {e}")
            raise
        finally:
            session.close()

    def get_all_products(self, active_only: bool = False) -> List[Product]:
        session = self._get_session()
        try:
            query = session.query(ProductDB)
            if active_only:
                query = query.filter(ProductDB.active == True)
            db_products = query.all()
            return [self._db_to_model(p) for p in db_products]
        finally:
            session.close()

    def update_product(self, product_id: int, **updates) -> bool:
        session = self._get_session()
        try:
            product = session.query(ProductDB).filter(ProductDB.id == product_id).first()
            if not product:
                return False
            for key, value in updates.items():
                if hasattr(product, key):
                    setattr(product, key, value)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating product {product_id}: {e}")
            return False
        finally:
            session.close()

    def delete_product(self, product_id: int) -> bool:
        session = self._get_session()
        try:
            product = session.query(ProductDB).filter(ProductDB.id == product_id).first()
            if product:
                session.delete(product)
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            logger.error(f"Error deleting product {product_id}: {e}")
            return False
        finally:
            session.close()

    # === Price History Methods ===

    def add_price_history(self, product_id: int, price: float) -> None:
        session = self._get_session()
        try:
            history = PriceHistoryDB(product_id=product_id, price=price)
            session.add(history)
            session.commit()

            # Update current_price on product
            session.query(ProductDB).filter(ProductDB.id == product_id).update(
                {ProductDB.current_price: price}
            )
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Error adding price history: {e}")
            raise
        finally:
            session.close()

    def get_product(self, product_id: int) -> Optional[Product]:
        """Alias for get_product_by_id (used by dashboard)"""
        return self.get_product_by_id(product_id)

    def get_price_history(self, product_id: int, limit: int = None) -> List[PriceHistoryModel]:
        """Get price history with optional limit"""
        session = self._get_session()
        try:
            query = session.query(PriceHistoryDB)\
                .filter(PriceHistoryDB.product_id == product_id)\
                .order_by(PriceHistoryDB.timestamp.asc())
            
            if limit is not None:
                query = query.limit(limit)
            
            records = query.all()
            return [
                PriceHistoryModel(
                    id=r.id,
                    product_id=r.product_id,
                    price=r.price,
                    timestamp=r.timestamp
                ) for r in records
            ]
        finally:
            session.close()
    # === Statistics ===

    def get_statistics(self) -> Dict[str, int]:
        session = self._get_session()
        try:
            total = session.query(ProductDB).count()
            active = session.query(ProductDB).filter(ProductDB.active == True).count()
            records = session.query(PriceHistoryDB).count()
            return {
                "total_products": total,
                "active_products": active,
                "price_records": records,
            }
        finally:
            session.close()

    # === Helper ===

    def _db_to_model(self, db_product) -> Optional[Product]:
        if not db_product:
            return None
        return Product(
            id=db_product.id,
            name=db_product.name,
            url=db_product.url,
            platform=db_product.platform,
            target_price=db_product.target_price,
            current_price=db_product.current_price,
            active=db_product.active,
            date_added=db_product.date_added
        )
    
    def get_latest_price(self, product_id: int) -> Optional[float]:
        """Get the most recent price for a product"""
        session = self._get_session()
        try:
            latest = session.query(PriceHistoryDB)\
                .filter(PriceHistoryDB.product_id == product_id)\
                .order_by(PriceHistoryDB.timestamp.desc())\
                .first()
            return latest.price if latest else None
        finally:
            session.close()