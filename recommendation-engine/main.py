# contextlib modülünden asenkron context manager desteği için asynccontextmanager dekoratörünü al
from contextlib import asynccontextmanager
# FastAPI framework'ün temel sınıfları
from fastapi import FastAPI
# CORS (Cross-Origin Resource Sharing) middleware'i eklemek için
from fastapi.middleware.cors import CORSMiddleware
# SQLAlchemy'nin ham SQL çalıştırmak için kullanılan text fonksiyonu (bağlantı testi için)
from sqlalchemy import text

# Uygulama yapılandırma ayarlarını (app_name, version, cors_origins vb.) içeren settings nesnesi
from config import settings
# Asenkron veritabanı motoru (async_engine) ve kapatma fonksiyonu (close_async_engine)
from database import async_engine, close_async_engine
# API endpoint'lerinin tanımlandığı router (örneğin /api/products gibi)
from api.endpoints import router

from logger_config import init_logging, close_logging, get_logger

# LIFESPAN YÖNETİMİ
# asynccontextmanager ile tanımlanan lifespan fonksiyonu, FastAPI'ye uygulama yaşam döngüsünü yönetmesi için tanıtılır.
# Bu fonksiyon, uygulama başlarken veritabanı havuzunu başlatır ve kapanırken temizler.
@asynccontextmanager
async def lifespan(app: FastAPI):

    init_logging()
    logger = get_logger("main")
    logger.info("Uygulama başlatılıyor...")

    # Uygulama başlarken async engine'in veritabanına bağlanabildiğini test et
    try:
        # async_engine.connect() ile geçici bir bağlantı al
        async with async_engine.connect() as conn:
            # Basit bir SELECT 1 sorgusu çalıştır - bağlantının sağlıklı olduğunu doğrular
            await conn.execute(text("SELECT 1"))
        # Bağlantı başarılı ise konsola bilgi yaz
        print("[LIFESPAN] Async engine connected successfully")
    except Exception as e:
        # Bağlantı hatası olursa hatayı konsola yazdır ve uygulamanın başlamasını engelle (raise)
        print(f"[LIFESPAN] Failed to connect database: {e}")
        raise
    
    yield  # API istekleri bu noktada çalışır (uygulama burada bekler)
    
    # Uygulama kapanırken (Ctrl+C, docker stop vb.) asenkron motoru kapat
    await close_async_engine()
    print("[LIFESPAN] Async engine closed")

# FastAPI uygulama nesnesini oluştur
app = FastAPI(
    title=settings.app_name,          # API başlığı (config'den alınır)
    version=settings.app_version,     # API versiyonu (config'den alınır)
    lifespan=lifespan,                # Yukarıda tanımlanan yaşam döngüsü yöneticisi
)

# CORS (Cross-Origin Resource Sharing) middleware'ini ekle
# Frontend (localhost:5173/3000) gibi farklı kökenlerden gelen isteklere izin verir
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,   # İzin verilen kökenler (config'den)
    allow_credentials=True,                # Çerez/authentication bilgilerine izin ver
    allow_methods=["*"],                   # Tüm HTTP metodlarına izin ver (GET, POST, ...)
    allow_headers=["*"],                   # Tüm başlıklara izin ver
)

# API router'ını ana uygulamaya ekle. Tüm endpoint'ler /api ile başlayacak.
app.include_router(router, prefix="/api")

# Kök endpoint (/) - sistemin sağlık kontrolü için basit bir mesaj döndürür
@app.get("/", tags=["Systems"])
def health_check():
    return {"status": "API is online", "message": f"{settings.app_name} is working."}


# Çalıştırmak için:
#   uvicorn main:app --reload
#
# Swagger UI (otomatik dökümantasyon):
#   http://localhost:8000/docs