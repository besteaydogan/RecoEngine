# database.py - Tüm veritabanı bağlantı yönetimi bu dosyada toplanmıştır.
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
from config import settings
import os

# Tüm SQLAlchemy ORM modellerinin türeyeceği temel sınıf
Base = declarative_base()

# Docker Compose ortamında DATABASE_URL ortam değişkeni tanımlanmış olabilir (postgresql://...)
env_url = os.getenv("DATABASE_URL")

if env_url:
    # Docker'dan geliyorsa, URL'yi asenkron sürücüye (asyncpg) uygun hale getir
    ASYNC_DATABASE_URL = env_url.replace("postgresql://", "postgresql+asyncpg://")
else:
    # Lokal geliştirme veya Docker dışı çalışma: config'teki (settings) bilgileri kullanarak URL oluştur
    ASYNC_DATABASE_URL = (
        f"postgresql+asyncpg://{settings.db_user}:{settings.db_pass}@"
        f"{settings.db_host}:{settings.db_port}/{settings.db_name}"
    )

# Asenkron SQLAlchemy motoru (engine) oluşturulur.
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,           
    pool_size=10,        
    max_overflow=5,       
)

# Asenkron oturum fabrikası (sessionmaker) oluşturulur.
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,         
    expire_on_commit=False,     
    class_=AsyncSession,       
)

async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session          # İstek sırasında session'ı endpoint'e ver, iş bitince kapat

async def init_async_engine():
    """Bağlantıyı test et (main.py lifespan'ında çağrılır)"""
    async with async_engine.connect() as conn:
        await conn.execute(text("SELECT 1"))   # Basit bir test sorgusu
    print("[DB] Async engine initialized")

async def close_async_engine():
    await async_engine.dispose()
    print("[DB] Async engine closed")