# database.py
# Tüm veritabanı bağlantı yönetimi bu dosyada toplanmıştır.
#
# İKİ MOTOR BİR ARADA (geçiş dönemi):
#   1) psycopg2 SimpleConnectionPool  → mevcut senkron endpoint'ler (dokunulmadı)
#   2) SQLAlchemy async engine        → yeni async endpoint'ler
#
# Geçiş tamamlanınca psycopg2 bölümü silinir, sadece SQLAlchemy kalır.

import contextlib
from pydantic_settings import BaseSettings, SettingsConfigDict

import psycopg2
from psycopg2 import pool as pg_pool

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from config import settings
import os
from sqlalchemy.orm import declarative_base

# Modellerin türeyeceği ana sınıfı tanımlıyoruz
Base = declarative_base()

# BÖLÜM 1 — psycopg2 senkron connection pool
# Mevcut endpoint'ler (recommendations, history, bestsellers) buna bağlı.
# Yeni endpoint'ler yazıldıkça bu bölüm küçülecek, sonunda silinecek.
_pool: pg_pool.ThreadedConnectionPool | None = None

# init_pool() ve close_pool() main.py lifespan'ında çağrılır, uygulama boyunca tek bir pool nesnesi kullanılır
def init_pool() -> None:
    global _pool
    _pool = pg_pool.ThreadedConnectionPool(
        minconn=2,
        maxconn=10,
        host=settings.db_host,
        database=settings.db_name,
        user=settings.db_user,
        password=settings.db_pass,
        port=settings.db_port,
    )
    print("[DB] psycopg2 Threaded pool oluşturuldu")

# close_pool() main.py lifespan'ında çağrılır, uygulama kapanırken pool'u düzgün şekilde kapatır
def close_pool() -> None:
    global _pool
    if _pool:
        _pool.closeall()
        print("[DB] psycopg2 Threaded pool kapatıldı")

# Decorator: bu fonksiyonu 'with' bloğu (Context Manager) ile kullanılabilir hale getirir
# get_db_connection() context manager'ı, psycopg2 pool'dan bir bağlantı alır, işlem bitince geri koyar
# Kullanım (senkron endpoint'lerde):
#   with get_db_connection() as conn:
#       with conn.cursor() as cur:
#           cur.execute(...)
@contextlib.contextmanager
def get_db_connection():
    if _pool is None:
        raise RuntimeError("Pool başlatılmadı.")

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
        # işlem başarılı olsa da olmasa da bağlantıyı pool'a geri verir, böylece bağlantı sızıntısı olmaz - resource leak
        _pool.putconn(conn)


# BÖLÜM 2 — SQLAlchemy async engine
# Yeni endpoint'ler ve crud.py bu motoru kullanır.
# asyncpg arka planda sürücü olarak çalışır ama doğrudan import edilmez.

# İYİLEŞTİRME 3: Kapasite Uyumsuzluğu Notu
# Toplam PostgreSQL bağlantımız şu an:
# Senkron (maxconn=10) + Asenkron (pool_size=10 + max_overflow=5) = Toplam 25 bağlantı.
# Eğer veritabanı max_connections ayarı 100 ise güvendeyiz. Ancak yatayda (horizontal) 
# 4 tane API sunucusu çalıştırırsak 25x4 = 100 limitini doldururuz. Buna dikkat edilmeli!

# 1. Önce Docker Compose'dan gelen DATABASE_URL'i okumayı deniyoruz
env_url = os.getenv("DATABASE_URL")

if env_url:
    # Docker'dan geliyorsa asenkron sürücüyü (+asyncpg) url'ye ekliyoruz
    ASYNC_DATABASE_URL = env_url.replace("postgresql://", "postgresql+asyncpg://")
else:
    # Lokal (Docker dışı) testler için config.py (settings) değerlerini kullanıyoruz
    ASYNC_DATABASE_URL = (
        f"postgresql+asyncpg://{settings.db_user}:{settings.db_pass}@{settings.db_host}:{settings.db_port}/{settings.db_name}"
    )

# asenkron bağlantı motoru oluşturulur
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,          # True yaparsan SQL sorgularını terminalde görürsün
    pool_size=10,        # havuzda hazırda bekleyen bağlantı sayısı
    max_overflow=5,      # ani yük artışında açılabilecek ekstra bağlantı
)

# her istekte yeni bir session oluşturacak olan factory sınıfı ayarlanır
# expire_on_commit=False → commit sonrası nesnelerin veritabanına tekrar sorgu atmadan kullanılabilmesini sağlar (default True'dur, yani commit sonrası nesneler "expire" olur ve tekrar sorgulanmadan erişilemez hale gelir)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,  # commit sonrası nesneye(orm) tekrar sorgu atmadan erişebilirsin
    class_=AsyncSession,
)

# FastAPI'nin 'Depends' (Dependency Injection) yapısı tarafından kullanılır.
# 'async with' bir asenkron Context Manager'dır. İstek gelince oturum açılır,
# yield ile uç noktaya (endpoint) verilir, iş bitince otomatik kapanır.
async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session

async def init_async_engine():
    """Asenkron motor başlangıç işlemleri (gerekirse buraya eklenebilir)"""
    print("[DB] SQLAlchemy Asenkron motor hazırlandı.")

async def close_async_engine():
    """Asenkron motorun bağlantılarını güvenlice kapatır."""
    await async_engine.dispose()
    print("[DB] SQLAlchemy Asenkron motor kapatıldı.")