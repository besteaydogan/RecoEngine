# orm_models.py
# Veritabanı tablolarını Python sınıfları olarak temsil eder.
# Pydantic ile ilgisi yok — sadece SQLAlchemy ORM tanımları.

from sqlalchemy import Column, String, Integer, DateTime, BigInteger, func, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import DeclarativeBase, relationship

# SQLAlchemy ORM'de tüm veritabanı tablosu modellerinin miras alarak tablo olarak tanımlanmasını sağlayan temel sınıftır.
class Base(DeclarativeBase):
    pass

class Product(Base):
    __tablename__ = "products"
    product_id  = Column(String, primary_key=True)
    category_id = Column(String, nullable=True)

class UserView(Base):
    __tablename__ = "user_views"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(String(100), nullable=False, index=True)
    product_id = Column(String, ForeignKey("products.product_id"), nullable=False)
    view_date  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    product = relationship("Product")

class BestSellerByCategory(Base):
    __tablename__ = "best_sellers_by_category"
    category_id    = Column(String(100), primary_key=True)
    product_id     = Column(String, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())  # ETL zamanı

class BestSellerGeneral(Base):
    __tablename__ = "best_sellers_general"
    product_id     = Column(String, primary_key=True)   # String, UUID değil!
    distinct_users = Column(BigInteger, nullable=False, default=0)
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())