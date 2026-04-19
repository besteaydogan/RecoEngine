# batch/etl.py
# orders tablosunda tarih kolonu (order_date vb.) BULUNMUYOR.
# Bu nedenle ETL tüm sipariş verisiyle çalışır, 30 günlük filtre uygulanmaz.

from datetime import datetime
from sqlalchemy import text
from database import async_engine
from api.orm_models import BestSellerGeneral, BestSellerByCategory, Base
from logger_config import get_logger
from cache import get_redis_client

log = get_logger(__name__)

# Genel en çok satanlar — tarih filtresi YOK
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
CATEGORY_BESTSELLERS_QUERY = """
WITH
sales_per_category AS (
    SELECT
        p.category_id                  AS category_id,
        p.product_id                   AS product_id,
        COUNT(DISTINCT o.user_id)      AS distinct_buyers
    FROM order_items oi
    JOIN orders   o ON oi.order_id   = o.order_id
    JOIN products p ON oi.product_id = p.product_id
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

# Bu fonksiyon ETL (Extract-Transform-Load) işlemini çalıştırır:
# - Veritabanındaki en çok satan ürünleri hesaplar
# - Önbelleği (Redis) temizler

async def run_etl() -> None:
    start = datetime.now()                     # Başlangıç zamanını al (süre hesaplamak için)
    log.info("ETL başlatıldı")                 # Log'a "ETL başladı" yaz

    redis_client = None                        # Redis bağlantısı için değişken (henüz yok)
    try:
        redis_client = await get_redis_client() # Redis'e bağlan (cache modülünden)

        async with async_engine.begin() as conn:   # Veritabanı oturumu aç (async engine ile)
            log.info("Tablo şemaları kontrol ediliyor...")
            await conn.run_sync(Base.metadata.create_all)  # Tablolar yoksa oluştur (senkron çalıştır)

            log.info("[1/2] Genel en çok satanlar hesaplanıyor...")
            await conn.execute(text(GENERAL_BESTSELLERS_QUERY))  # Genel en çok satanları hesaplayan SQL sorgusunu çalıştır
            log.info("      best_sellers_general güncellendi ✓")

            log.info("[2/2] Kategori bazlı en çok satanlar hesaplanıyor...")
            await conn.execute(text(CATEGORY_BESTSELLERS_QUERY))  # Kategori bazlı sorguyu çalıştır
            log.info("      best_sellers_by_category güncellendi ✓")

        if redis_client:                       # Eğer Redis bağlantısı varsa
            await redis_client.delete("bestsellers:all")  # Genel önbellek anahtarını sil
            keys = []                          # Silinecek anahtarları toplamak için boş liste
            async for key in redis_client.scan_iter("bestsellers:*"):  # "bestsellers:" ile başlayan tüm anahtarları tara
                keys.append(key)               # Her bulunan anahtarı listeye ekle
            if keys:                           # Eğer silinecek anahtar varsa
                await redis_client.delete(*keys)  # Hepsini tek komutla sil
            log.info(f"Cache temizlendi")      # Log'a önbelleğin temizlendiğini yaz

        elapsed = (datetime.now() - start).total_seconds()  # Geçen süreyi hesapla (saniye)
        log.info(f"ETL tamamlandı — süre: {elapsed:.2f}s")   # Başarılı bitiş mesajı

    except Exception as e:                     # Herhangi bir hata olursa
        log.error(f"ETL sürecinde beklenmedik hata: {e}")  # Hatayı logla (işlem kesilir)