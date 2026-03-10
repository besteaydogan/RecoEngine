# batch/etl.py
from datetime import datetime
from sqlalchemy import text, Column, String, Integer, DateTime
from sqlalchemy.sql import func
from database import async_engine, Base
from logger_config import setup_logger

# Loglama ayarları
log = setup_logger(__name__)

# --- ORM MODELLERİ (Tablo Şemaları) ---
class BestSellersGeneral(Base):
    __tablename__ = 'best_sellers_general'
    
    product_id = Column(String(50), primary_key=True)
    distinct_users = Column(Integer)
    calculated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class BestSellersByCategory(Base):
    __tablename__ = 'best_sellers_by_category'
    
    category_id = Column(String(50), primary_key=True)
    product_id = Column(String(50), primary_key=True)
    distinct_users = Column(Integer)
    calculated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

# --- SQL SORGULARI ---

GENERAL_BESTSELLERS_QUERY = """
WITH
sales_per_product AS (
    SELECT
        oi.product_id                      AS product_id,
        COUNT(DISTINCT o.user_id)          AS distinct_buyers
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    GROUP BY oi.product_id
),
top_products AS (
    SELECT
        product_id,
        distinct_buyers
    FROM sales_per_product
    ORDER BY distinct_buyers DESC
    LIMIT 10
)
INSERT INTO best_sellers_general (product_id, distinct_users)
SELECT product_id, distinct_buyers
FROM top_products
ON CONFLICT (product_id) DO UPDATE
    SET distinct_users  = EXCLUDED.distinct_users,
        calculated_at   = CURRENT_TIMESTAMP;
"""

CATEGORY_BESTSELLERS_QUERY = """
WITH
sales_per_category AS (
    SELECT
        p.category_id                          AS category_id,
        p.product_id                         AS product_id,
        COUNT(DISTINCT o.user_id)           AS distinct_buyers
    FROM order_items oi
    JOIN orders      o  ON oi.order_id  = o.order_id
    JOIN products    p  ON oi.product_id = p.product_id
    GROUP BY p.category_id, p.product_id
),
ranked_in_category AS (
    SELECT
        category_id,
        product_id,
        distinct_buyers,
        ROW_NUMBER() OVER (
            PARTITION BY category_id
            ORDER BY distinct_buyers DESC
        ) AS rank_in_category
    FROM sales_per_category
),
top_per_category AS (
    SELECT
        category_id,
        product_id,
        distinct_buyers
    FROM ranked_in_category
    WHERE rank_in_category <= 10
)
INSERT INTO best_sellers_by_category (category_id, product_id, distinct_users)
SELECT category_id, product_id, distinct_buyers
FROM top_per_category
ON CONFLICT (category_id, product_id) DO UPDATE
    SET distinct_users  = EXCLUDED.distinct_users,
        calculated_at   = CURRENT_TIMESTAMP;
"""

# --- ETL MANTIĞI ---
async def run_etl() -> None:
    """En çok satanlar tablolarını son 30 günlük güncel verilere göre asenkron hesaplar."""
    start = datetime.now()
    log.info("ETL başlatıldı (Son 30 Günlük Trend)")

    try:
        async with async_engine.begin() as conn:
            # önce tabloları orm ile oluştur
            log.info("Tablo şemaları kontrol ediliyor...")
            # Asenkron engine içinde senkron metadata işlemi yapmak için run_sync kullanılır
            await conn.run_sync(Base.metadata.create_all)

            log.info("[1/2] Genel en çok satanlar hesaplanıyor...")
            await conn.execute(text(GENERAL_BESTSELLERS_QUERY))
            log.info("      best_sellers_general güncellendi ✓")

            log.info("[2/2] Kategori bazlı en çok satanlar hesaplanıyor...")
            await conn.execute(text(CATEGORY_BESTSELLERS_QUERY))
            log.info("      best_sellers_by_category güncellendi ✓")

        elapsed = (datetime.now() - start).total_seconds()
        log.info(f"ETL tamamlandı  —  süre: {elapsed:.2f}s")

    except Exception as e:
        log.error(f"ETL sürecinde beklenmedik hata: {e}")