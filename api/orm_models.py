# orm_models.py
# Veritabanı tablolarını Python sınıfları olarak temsil eder.
from sqlalchemy import Column, String, Integer, DateTime, BigInteger, LargeBinary, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship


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
    product_id = Column(String, nullable=False)  # ForeignKey KALDIRILDI
    view_date  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ProcessedKafkaEvent(Base):
    __tablename__ = "processed_kafka_events"

    event_key = Column(LargeBinary(32), primary_key=True)


class BestSellerByCategory(Base):
    __tablename__ = "best_sellers_by_category"

    category_id    = Column(String(100), primary_key=True)
    product_id     = Column(String, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)
    # onupdate=func.now(): ETL her çalıştığında otomatik güncellenir
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())


class BestSellerGeneral(Base):
    __tablename__ = "best_sellers_general"

    product_id     = Column(String, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())
