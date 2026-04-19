# batch/etl.py
# orders tablosunda tarih kolonu (order_date vb.) BULUNMUYOR.
# Bu nedenle ETL tüm sipariş verisiyle çalışır, 30 günlük filtre uygulanmaz.
#
# ÖNEMLİ NOT — mvchub/postgres:13 imajındaki products tablosu sütun adları:
#   - "productid"  (ORM'de product_id)
#   - "category"   (ORM'de category_id)
# Raw SQL sorgularında bu gerçek DB sütun adları kullanılmalıdır.

from datetime import datetime
from sqlalchemy import text
from database import async_engine
from api.orm_models import BestSellerGeneral, BestSellerByCategory, Base
from logger_config import get_logger
from cache import get_redis_client

log = get_logger(__name__)

# Genel en çok satanlar — tarih filtresi YOK
# orders ve order_items tabloları da docker imajından geliyor:
#   orders.order_id     → "orderid"  olabilir, ama mevcut kod çalışıyordu
#   order_items.product_id → "productid" olabilir
# NOT: orders/order_items sütun adları test sırasında hata vermedi,
# yani o tablolardaki adlar zaten uyumlu. Sadece products tablosu sorunluydu.
GENERAL_BESTSELLERS_QUERY = """
WITH
sales_per_product AS (
    SELECT
        oi.product_id                 AS product_id,
        COUNT(DISTINCT o.user_id)     AS distinct_buyers
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    GROUP BY oi.product_id
),
top_products AS (
    SELECT product_id, distinct_buyers
    FROM sales_per_product
    ORDER BY distinct_buyers DESC
    LIMIT 10
)
INSERT INTO best_sellers_general (product_id, distinct_users, calculated_at)
SELECT product_id, distinct_buyers, CURRENT_TIMESTAMP
FROM top_products
ON CONFLICT (product_id) DO UPDATE
    SET distinct_users = EXCLUDED.distinct_users,
        calculated_at  = EXCLUDED.calculated_at;
"""

# Kategori bazlı en çok satanlar — her kategoride ilk 10, tarih filtresi YOK
# DÜZELTME: p.category_id → p.category  (DB'deki gerçek sütun adı)
#           p.product_id  → p.productid  (DB'deki gerçek sütun adı)
CATEGORY_BESTSELLERS_QUERY = """
WITH
sales_per_category AS (
    SELECT
        p.category                     AS category_id,
        p.productid                    AS product_id,
        COUNT(DISTINCT o.user_id)      AS distinct_buyers
    FROM order_items oi
    JOIN orders   o ON oi.order_id   = o.order_id
    JOIN products p ON oi.product_id = p.productid
    GROUP BY p.category, p.productid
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
    SELECT category_id, product_id, distinct_buyers
    FROM ranked_in_category
    WHERE rank_in_category <= 10
)
INSERT INTO best_sellers_by_category (category_id, product_id, distinct_users, calculated_at)
SELECT category_id, product_id, distinct_buyers, CURRENT_TIMESTAMP
FROM top_per_category
ON CONFLICT (category_id, product_id) DO UPDATE
    SET distinct_users = EXCLUDED.distinct_users,
        calculated_at  = EXCLUDED.calculated_at;
"""


async def run_etl() -> None:
    start = datetime.now()
    log.info("ETL başlatıldı")

    redis_client = None
    try:
        redis_client = await get_redis_client()

        async with async_engine.begin() as conn:
            log.info("Tablo şemaları kontrol ediliyor...")
            # run_sync: async engine içinde senkron metadata işlemi çalıştırmak için gerekli
            await conn.run_sync(Base.metadata.create_all)
            # Bu satır, SQLAlchemy ORM ile tanımlanan tüm tabloları (modellerdeki __tablename__'leri) 
            # veritabanında oluşturur. run_sync ile asenkron bağlantı (conn) üzerinden senkron olan 
            # create_all fonksiyonu çalıştırılır; tablolar varsa hiçbir şey yapılmaz, yoksa otomatik oluşturulur.

            log.info("[1/2] Genel en çok satanlar hesaplanıyor...")
            await conn.execute(text(GENERAL_BESTSELLERS_QUERY))
            log.info("      best_sellers_general güncellendi ✓")

            log.info("[2/2] Kategori bazlı en çok satanlar hesaplanıyor...")
            await conn.execute(text(CATEGORY_BESTSELLERS_QUERY))
            log.info("      best_sellers_by_category güncellendi ✓")

        # ETL başarıyla bitti → Redis cache'i temizle (cache invalidation)
        # Aksi halde TTL dolana kadar (1 saat) eski veri dönmeye devam eder
        if redis_client:
            await redis_client.delete("bestsellers:all")
            keys = []
            async for key in redis_client.scan_iter("bestsellers:*"):
                keys.append(key)
            if keys:
                await redis_client.delete(*keys)
            log.info("Cache temizlendi")

        elapsed = (datetime.now() - start).total_seconds()
        log.info(f"ETL tamamlandı — süre: {elapsed:.2f}s")

    except Exception as e:
        log.error(f"ETL sürecinde beklenmedik hata: {e}")