import os
import psycopg2
from psycopg2 import extras
from dotenv import load_dotenv
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import logging
from datetime import datetime

# Loglama: print() yerine logging kullan — zaman damgası + seviye otomatik eklenir
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# Bağlantı bilgileri .env dosyasında saklanır, güvenlik için kodun içine yazılmaz
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASS"),
    "port": os.getenv("DB_PORT")
}

# GENERAL BEST SELLERS QUERY
#  CTE (Common Table Expression) = WITH bloğu
#  Her WITH bloğu bir "geçici, isimli sorgu" tanımlar.
#  Bunu alt sorgu (subquery) gibi düşün ama çok daha okunabilir.

#  Bu sorgunun mantığı:
#    sales_per_product → hangi ürünü kaç farklı kişi aldı?
#    top_products      → en fazla kişinin aldığı ilk 10 ürün
#    Son INSERT        → sonuçları tabloya yaz (varsa güncelle)

GENERAL_BESTSELLERS_QUERY = """
WITH
sales_per_product AS (
    SELECT
        oi.product_id                       AS product_id,
        COUNT(DISTINCT o.user_id)           AS distinct_buyers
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


# CATEGORY BEST SELLERS QUERY

#  Mantık:
#    sales_per_category → kategori + ürün bazında alıcı sayısı
#    ranked_in_category → her kategori içinde ürünleri sırala (ROW_NUMBER)
#    top_per_category   → her kategorinin sadece ilk 10'unu filtrele
#    Son INSERT         → tabloya yaz (varsa güncelle)

#  ROW_NUMBER() OVER (PARTITION BY category ORDER BY distinct_buyers DESC)
#  →  "Her kategori için ayrı bir sıralama yap" demek.
#    Elektronik: 1,2,3...10
#    Giyim:      1,2,3...10
#    Ev:         1,2,3...10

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

# ANA ETL FONKSİYONU
def run_etl() -> None:
    """
    İki best_sellers tablosunu güncel verilere göre yeniden hesaplar.
    Her çalıştırmada mevcut kayıtlar güncellenir (UPSERT), tablo sıfırlanmaz.
    """
    start = datetime.now()
    log.info("ETL başlatıldı")

    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        # — Genel en çok satanlar —
        log.info("[1/2] Genel en çok satanlar hesaplanıyor...")
        cur.execute(GENERAL_BESTSELLERS_QUERY)
        log.info("      best_sellers_general güncellendi ✓")

        # — Kategori bazlı en çok satanlar —
        log.info("[2/2] Kategori bazlı en çok satanlar hesaplanıyor...")
        cur.execute(CATEGORY_BESTSELLERS_QUERY)
        log.info("      best_sellers_by_category güncellendi ✓")

        conn.commit()

        elapsed = (datetime.now() - start).total_seconds()
        log.info(f"ETL tamamlandı  —  süre: {elapsed:.2f}s")

    except psycopg2.Error as e:
        log.error(f"Veritabanı hatası: {e}")
        if conn:
            conn.rollback()

    except Exception as e:
        log.error(f"Beklenmedik hata: {e}")
        if conn:
            conn.rollback()

    finally:
        if conn:
            cur.close()
            conn.close()


# SCHEDULER — Otomatik Zamanlama
#
#  BackgroundScheduler:
#    API (FastAPI/Uvicorn) ile aynı Python sürecinde çalışır.
#    Arka planda ayrı bir thread açar — ana uygulamayı bloklamaz.
#    main.py'daki lifespan bloğunda başlatılıp durdurulur.
#
#  İki farklı zamanlama seçeneği sunulmuştur:
#    SEÇENEK A: Her gece 02:00 — production'a uygundur
#    SEÇENEK B: Her N dakikada bir — geliştirme/test için uygundur

def create_scheduler(mode: str = "cron") -> BackgroundScheduler:
    """
    ETL'i otomatik çalıştıran scheduler'ı oluşturur ve döndürür.

    Args:
        mode:
          "cron"     → her gece 02:00'de çalışır (production)
          "interval" → her 30 dakikada bir çalışır (geliştirme/test)

    Kullanım (main.py'da):
        scheduler = create_scheduler(mode="cron")
        scheduler.start()
        # ... uygulama çalışır ...
        scheduler.shutdown()
    """
    scheduler = BackgroundScheduler()

    if mode == "cron":
        # CronTrigger: Linux cron syntax'ı gibi — saat:dakika belirle
        # hour=2, minute=0 → her gece 02:00
        trigger = CronTrigger(hour=2, minute=0)
        log.info("Scheduler: her gece 02:00'de ETL çalışacak")

    else:  # "interval"
        # IntervalTrigger: N birimde bir çalış
        # minutes=30 → her 30 dakikada bir
        trigger = IntervalTrigger(minutes=30)
        log.info("Scheduler: her 30 dakikada bir ETL çalışacak (test modu)")

    scheduler.add_job(
        func=run_etl,           # çalıştırılacak fonksiyon
        trigger=trigger,
        id="etl_job",           # job'a isim ver (iptal/kontrol için)
        replace_existing=True,  # aynı id'li eski job varsa değiştir
        misfire_grace_time=300, # scheduler geç kalırsa 5 dakikaya kadar yine de çalıştır
    )

    return scheduler


# ════════════════════════════════════════════════════════════════════
# MANUEL ÇALIŞTIRMA (terminal)
# ════════════════════════════════════════════════════════════════════
#
#  python batch/etl.py          → ETL'i bir kez çalıştır
#  python batch/etl.py --watch  → scheduler'ı başlat (test modu)

if __name__ == "__main__":
    import sys

    if "--watch" in sys.argv:
        # Scheduler'ı başlat ve uygulamayı canlı tut (Ctrl+C ile çık)
        log.info("Watch modu: scheduler başlatılıyor...")
        scheduler = create_scheduler(mode="interval")
        scheduler.start()
        log.info("Scheduler çalışıyor. Çıkmak için Ctrl+C basın.")
        try:
            # Sonsuz döngü — scheduler arka planda çalışmaya devam eder
            import time
            while True:
                time.sleep(60)
        except (KeyboardInterrupt, SystemExit):
            scheduler.shutdown()
            log.info("Scheduler durduruldu.")
    else:
        # Tek seferlik çalıştır
        run_etl()