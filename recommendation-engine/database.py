# database.py
# Tüm veritabanı bağlantı yönetimi bu dosyada toplanmıştır.
#
# İKİ MOTOR BİR ARADA (geçiş dönemi):
#   1) psycopg2 SimpleConnectionPool  → mevcut senkron endpoint'ler (dokunulmadı)
#   2) SQLAlchemy async engine        → yeni async endpoint'ler
#
# Geçiş tamamlanınca psycopg2 bölümü silinir, sadece SQLAlchemy kalır.

import os
import contextlib
from pathlib import Path
from dotenv import load_dotenv

import psycopg2
from psycopg2 import pool as pg_pool

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

# .env dosyasının yolunu bulup içindeki değişkenleri sisteme yükler
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "mydb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "")
DB_PORT = os.getenv("DB_PORT", "5432")

# BÖLÜM 1 — psycopg2 senkron connection pool
# Mevcut endpoint'ler (recommendations, history, bestsellers) buna bağlı.
# Yeni endpoint'ler yazıldıkça bu bölüm küçülecek, sonunda silinecek.

_pool: pg_pool.SimpleConnectionPool | None = None

# init_pool() ve close_pool() main.py lifespan'ında çağrılır, uygulama boyunca tek bir pool nesnesi kullanılır
def init_pool() -> None:
    global _pool
    _pool = pg_pool.SimpleConnectionPool(
        minconn=2,
        maxconn=10,
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT,
    )
    print("[DB] psycopg2 pool oluşturuldu (min=2, max=10)")

# close_pool() main.py lifespan'ında çağrılır, uygulama kapanırken pool'u düzgün şekilde kapatır
def close_pool() -> None:
    global _pool
    if _pool:
        _pool.closeall()
        print("[DB] psycopg2 pool kapatıldı")

# Decorator: bu fonksiyonu 'with' bloğu (Context Manager) ile kullanılabilir hale getirir
# get_db_connection() context manager'ı, psycopg2 pool'dan bir bağlantı alır, işlem bitince geri koyar
# Kullanım (senkron endpoint'lerde):
#   with get_db_connection() as conn:
#       with conn.cursor() as cur:
#           cur.execute(...)
@contextlib.contextmanager
def get_db_connection():
    if _pool is None:
        raise RuntimeError("Pool başlatılmadı. init_pool() çağrıldı mı?")

    # pool'dan bir bağlantı alır, işlemler yapılır, sonra bağlantıyı geri verir
    conn = _pool.getconn()
    try:
        # işlemler sırasında hata olursa rollback yapar ve hatayı yükseltir, böylece uygulama çökmez ama hatanın farkına varılır
        yield conn
    except Exception:
        # hata durumunda yapılan değişiklikleri geri alır, böylece veritabanı tutarlı kalır
        conn.rollback()
        raise
    finally:
        # işlem başarılı olsa da olmasa da bağlantıyı pool'a geri verir, böylece bağlantı sızıntısı olmaz
        _pool.putconn(conn)


# BÖLÜM 2 — SQLAlchemy async engine
# Yeni endpoint'ler ve crud.py bu motoru kullanır.
# asyncpg arka planda sürücü olarak çalışır ama doğrudan import edilmez.

# postgresql+asyncpg:// → SQLAlchemy'ye asyncpg sürücüsünü kullanmasını söyler
ASYNC_DATABASE_URL = (
    f"postgresql+asyncpg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# asenkron bağlantı motoru oluşturulur, havuzlama ve diğer ayarlar burada yapılır
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,          # True yaparsan SQL sorgularını terminalde görürsün - şuan gözükmüyor
    pool_size=5,         # havuzda hazırda bekleyen bağlantı sayısı
    max_overflow=5,      # ani yük artışında açılabilecek ekstra bağlantı
)

# her istekte yeni bir session oluşturacak olan factory sınıfı ayarlanır
# expire_on_commit=False → commit sonrası nesnelerin veritabanına tekrar sorgu atmadan kullanılabilmesini sağlar (default True'dur, yani commit sonrası nesneler "expire" olur ve tekrar sorgulanmadan erişilemez hale gelir)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,  # commit sonrası nesneye(orm) tekrar sorgu atmadan erişebilirsin
    class_=AsyncSession,
)


async def get_async_session():
    # FastAPI'nin 'Depends' (Dependency Injection) yapısı tarafından kullanılır.
    # 'async with' bir asenkron Context Manager'dır. İstek gelince oturum açılır,
    # yield ile uç noktaya (endpoint) verilir, iş bitince otomatik kapanır.
    async with AsyncSessionLocal() as session:
        yield session