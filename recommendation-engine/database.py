# database.py - Tüm veritabanı bağlantı yönetimi bu dosyada toplanmıştır.

# SQLAlchemy'nin asenkron motor, oturum fabrikası ve asenkron oturum sınıfını içe aktar
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
# Declarative tablo modellemesi için temel sınıf
from sqlalchemy.orm import declarative_base
# Ham SQL sorguları için text fonksiyonu (bağlantı testinde kullanılacak)
from sqlalchemy import text
# Uygulama yapılandırmalarını (db kullanıcı, şifre vb.) almak için settings nesnesi
from config import settings
# Ortam değişkenlerine erişmek için os modülü
import os

# Tüm SQLAlchemy ORM modellerinin türeyeceği temel sınıf
Base = declarative_base()

# Docker Compose ortamında DATABASE_URL ortam değişkeni tanımlanmış olabilir (postgresql://...)
# Önce bu değişkeni almayı dene
env_url = os.getenv("DATABASE_URL")

if env_url:
    # Docker'dan geliyorsa, URL'yi asenkron sürücüye (asyncpg) uygun hale getir
    # Örneğin: postgresql://user:pass@host/db -> postgresql+asyncpg://user:pass@host/db
    ASYNC_DATABASE_URL = env_url.replace("postgresql://", "postgresql+asyncpg://")
else:
    # Lokal geliştirme veya Docker dışı çalışma: config'teki (settings) bilgileri kullanarak URL oluştur
    ASYNC_DATABASE_URL = (
        f"postgresql+asyncpg://{settings.db_user}:{settings.db_pass}@"
        f"{settings.db_host}:{settings.db_port}/{settings.db_name}"
    )

# Asenkron SQLAlchemy motoru (engine) oluşturulur.
# Bu motor, havuz yönetimi ve bağlantıların oluşturulmasından sorumludur.
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,           # True yapılırsa tüm SQL sorguları konsola yazdırılır (debug için)
    pool_size=10,         # Havuzda sabit tutulacak bağlantı sayısı
    max_overflow=5,       # Ani yük anında pool_size'a ek olarak açılabilecek maksimum bağlantı
)

# Asenkron oturum fabrikası (sessionmaker) oluşturulur.
# Bu fabrika, her istek için yeni bir AsyncSession nesnesi üretir.
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,          # Bu fabrikayı yukarıdaki motora bağla
    expire_on_commit=False,     # Commit sonrası ORM nesnelerini "expire" etme (tekrar sorgulama gerektirmez)
    class_=AsyncSession,        # Kullanılacak oturum sınıfı (AsyncSession)
)

# FastAPI'nin Dependency Injection (Depends) mekanizması için kullanılacak olan yardımcı fonksiyon.
# Her istek için yeni bir oturum açar, işlem bitince otomatik kapatır.
async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session          # İstek sırasında session'ı endpoint'e ver, iş bitince kapat

# Uygulama başlangıcında (lifespan) çağrılacak olan fonksiyon.
# Motorun gerçekten veritabanına bağlanabildiğini test eder.
async def init_async_engine():
    """Bağlantıyı test et (main.py lifespan'ında çağrılır)"""
    async with async_engine.connect() as conn:
        await conn.execute(text("SELECT 1"))   # Basit bir test sorgusu
    print("[DB] Async engine initialized")

# Uygulama kapanırken (lifespan) çağrılacak fonksiyon.
# Motorun tüm bağlantılarını düzgün şekilde kapatır, kaynak sızıntısını önler.
async def close_async_engine():
    await async_engine.dispose()
    print("[DB] Async engine closed")

# dispose() tüm aktif bağlantı havuzunu temizler ve kapatır; uygulama kapanırken kaynak sızıntısını önlemek için close_async_engine içinde çağrılır.

