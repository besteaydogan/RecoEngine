# orm_models.py
# Veritabanı tablolarını Python sınıfları olarak temsil eder.
# Pydantic ile ilgisi yok — sadece SQLAlchemy ORM tanımları.
#
# ÖNEMLİ NOT — mvchub/postgres:13 imajındaki gerçek sütun adları:
#
#   products tablosu (docker imajıyla gelen, değiştiremeyiz):
#     - "productid"   → Python'da product_id olarak erişiyoruz
#     - "category"    → Python'da category_id olarak erişiyoruz
#
#   user_views, best_sellers_* tabloları (bizim ORM/ETL'in oluşturduğu):
#     - sütun adları zaten snake_case, sorun yok
#
# SQLAlchemy'de DB sütun adı ile Python attribute adını ayırma:
#     Column("db_deki_gercek_ad", Tip, ...)
# Bu sayede SQL'de "productid"/"category" yazılır,
# Python kodunda .product_id / .category_id ile erişilir.

from sqlalchemy import Column, String, Integer, DateTime, BigInteger, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    # DB'de gerçek sütun adı "productid" (alt çizgisiz)
    # Python'da product_id olarak kullanıyoruz → Column("db_adı", Tip)
    product_id  = Column("productid", String, primary_key=True)

    # DB'de gerçek sütun adı "category" (id yok, sadece category)
    # Python'da category_id olarak kullanıyoruz
    category_id = Column("category", String, nullable=True)


class UserView(Base):
    __tablename__ = "user_views"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    # user_id: sık sorgulanan sütun, index=True ile O(log n) arama hızı
    user_id    = Column(String(100), nullable=False, index=True)
    # ForeignKey: DB'deki gerçek tablo.sütun adıyla yazılır → "products.productid"
    product_id = Column(String, ForeignKey("products.productid"), nullable=False)
    view_date  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # relationship: UserView.product erişiminde SQLAlchemy otomatik JOIN yapar
    product = relationship("Product")


class BestSellerByCategory(Base):
    __tablename__ = "best_sellers_by_category"

    # Bu tablo ETL tarafından oluşturulur, sütun adları bizim belirlediğimiz
    # (category_id, product_id) composite PK: aynı ürün farklı kategorilerde olabilir
    category_id    = Column(String(100), primary_key=True)
    product_id     = Column(String, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)
    # onupdate=func.now(): ETL her çalıştığında otomatik güncellenir
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())


class BestSellerGeneral(Base):
    __tablename__ = "best_sellers_general"

    # Bu tablo da ETL tarafından oluşturulur
    # String tipi: diğer tablolarla JOIN uyumu için UUID değil String
    product_id     = Column(String, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)
    calculated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())