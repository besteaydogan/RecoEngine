from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

# Uygulama yapılandırma ayarlarını (app_name, version, cors_origins vb.) içeren settings nesnesi
from config import settings
from database import async_engine, close_async_engine
from api.endpoints import router

from logger_config import init_logging, close_logging, get_logger

# LIFESPAN YÖNETİMİ
@asynccontextmanager
async def lifespan(app: FastAPI):

    init_logging()
    logger = get_logger("main")
    logger.info("Uygulama başlatılıyor...")

    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        print("[LIFESPAN] Async engine connected successfully")
    except Exception as e:
        print(f"[LIFESPAN] Failed to connect database: {e}")
        raise
    
    yield 
    
    await close_async_engine()
    print("[LIFESPAN] Async engine closed")

# FastAPI uygulama nesnesini oluştur
app = FastAPI(
    title=settings.app_name,          # API başlığı (config'den alınır)
    version=settings.app_version,     # API versiyonu (config'den alınır)
    lifespan=lifespan,                # Yukarıda tanımlanan yaşam döngüsü yöneticisi
)

# CORS (Cross-Origin Resource Sharing) middleware'ini ekle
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