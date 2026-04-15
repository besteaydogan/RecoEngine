# batch/etl.py
# Bu modül, en çok satan ürün tablolarını (genel ve kategori bazlı) güncelleyen ETL sürecini yönetir.
# ETL tamamlandığında, ilgili Redis cache key'leri temizlenir, böylece API en güncel veriyi döndürür.

from datetime import datetime
from sqlalchemy import text
from sqlalchemy.sql import func
from database import async_engine
# ORM modelleri artık api/orm_models.py'den import edilmeli (tekrar tanımlama yapılmaz)
from api.orm_models import BestSellerGeneral, BestSellerByCategory, Base
from logger_config import get_logger
# Redis cache işlemleri için gerekli yardımcılar (cache.py'nin bu fonksiyonları sağladığı varsayılır)
from cache import get_redis_client

log = get_logger(__name__)

# --- SQL SORGULARI ---
# Genel en çok satanlar (tüm kategoriler) – son 30 günlük veriye göre
GENERAL_BESTSELLERS_QUERY = """
WITH
sales_per_product AS (
    SELECT
        oi.product_id                      AS product_id,
        COUNT(DISTINCT o.user_id)          AS distinct_buyers
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_date >= CURRENT_DATE - INTERVAL '30 days'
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
INSERT INTO best_sellers_general (product_id, distinct_users, calculated_at)
SELECT product_id, distinct_buyers, CURRENT_TIMESTAMP
FROM top_products
ON CONFLICT (product_id) DO UPDATE
    SET distinct_users  = EXCLUDED.distinct_users,
        calculated_at   = EXCLUDED.calculated_at;
"""

# Kategori bazlı en çok satanlar – her kategoride ilk 10
CATEGORY_BESTSELLERS_QUERY = """
WITH
sales_per_category AS (
    SELECT
        p.category_id                          AS category_id,
        p.product_id                           AS product_id,
        COUNT(DISTINCT o.user_id)              AS distinct_buyers
    FROM order_items oi
    JOIN orders      o  ON oi.order_id  = o.order_id
    JOIN products    p  ON oi.product_id = p.product_id
    WHERE o.order_date >= CURRENT_DATE - INTERVAL '30 days'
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
INSERT INTO best_sellers_by_category (category_id, product_id, distinct_users, calculated_at)
SELECT category_id, product_id, distinct_buyers, CURRENT_TIMESTAMP
FROM top_per_category
ON CONFLICT (category_id, product_id) DO UPDATE
    SET distinct_users  = EXCLUDED.distinct_users,
        calculated_at   = EXCLUDED.calculated_at;
"""

async def run_etl() -> None:
    """
    En çok satanlar tablolarını günceller ve ilgili Redis cache'leri temizler.
    - Tablolar yoksa oluşturulur.
    - Genel ve kategori bazlı sorgular çalıştırılır.
    - ETL tamamlandığında 'bestsellers:all' ve 'bestsellers:*' pattern'ine uyan tüm cache key'leri silinir.
    """
    start = datetime.now()
    log.info("ETL başlatıldı (Son 30 Günlük Trend)")

    redis_client = None
    try:
        # Redis bağlantısını al (cache.py'nin sağladığı async client)
        redis_client = await get_redis_client()

        async with async_engine.begin() as conn:
            # Tabloları kontrol et / oluştur (eğer yoksa)
            log.info("Tablo şemaları kontrol ediliyor...")
            await conn.run_sync(Base.metadata.create_all)

            log.info("[1/2] Genel en çok satanlar hesaplanıyor...")
            await conn.execute(text(GENERAL_BESTSELLERS_QUERY))
            log.info("      best_sellers_general güncellendi ✓")

            log.info("[2/2] Kategori bazlı en çok satanlar hesaplanıyor...")
            await conn.execute(text(CATEGORY_BESTSELLERS_QUERY))
            log.info("      best_sellers_by_category güncellendi ✓")

        # ETL başarılı tamamlandı, şimdi cache'leri temizle
        if redis_client:
            # 1. Genel bestseller cache'ini sil
            await redis_client.delete("bestsellers:all")
            log.info("Cache temizlendi: bestsellers:all")

            # 2. Tüm kategori bazlı cache'leri sil (pattern: bestsellers:*)
            #    Örn: bestsellers:electronics, bestsellers:books, ...
            keys = []
            async for key in redis_client.scan_iter("bestsellers:*"):
                keys.append(key)
            if keys:
                await redis_client.delete(*keys)
                log.info(f"Cache temizlendi: {len(keys)} adet kategori key'i")
            else:
                log.info("Silinecek kategori cache'i bulunamadı")

        elapsed = (datetime.now() - start).total_seconds()
        log.info(f"ETL tamamlandı  —  süre: {elapsed:.2f}s")

    except Exception as e:
        log.error(f"ETL sürecinde beklenmedik hata: {e}")
        # Hata durumunda cache temizleme yapılmaz, eski cache'ler kalır (bayat veri riski)
        # İsterseniz burada da kısmi temizlik yapabilirsiniz, ancak genellikle ETL hatasında cache bozulmaz.

# Not: Eğer cache.py'de get_redis_client yoksa, aşağıdaki gibi doğrudan redis bağlantısı da kullanılabilir:
# from redis.asyncio import Redis
# redis_client = Redis.from_url("redis://redis:6379/0", decode_responses=True)
# Ancak projede mevcut cache modülünü kullanmak daha tutarlıdır.