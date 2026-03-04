from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_async_engine, close_async_engine
from api.endpoints import router

# LIFESPAN YÖNETİMİ
# asynccontextmanager ile tanımlanan lifespan fonksiyonu, FastAPI'ye uygulama yaşam döngüsünü yönetmesi için tanıtılır. 
# Bu fonksiyon, uygulama başlarken veritabanı havuzunu başlatır.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uygulama başlarken yapılacak işlemler
    # psycopg2 pool'u başlatır, böylece tüm endpoint'ler bu havuzu kullanarak veritabanına bağlanabilir
    # SQLAlchemy async engine de bu aşamada başlatılabilir, ancak burada sadece psycopg2 pool'u başlatıyoruz çünkü mevcut endpoint'ler onu kullanıyor. Yeni endpoint'ler yazıldıkça SQLAlchemy'ye geçiş yapacağız.
    await init_async_engine()  # SQLAlchemy async engine'i başlatır - yeni endpoint'ler bunu kullanacak
    print("[LIFESPAN] SQLAlchemy async engine hazır")

    yield  # Uygulama çalışırken bu noktada kalır - API isteklerini karşılar, scheduler arka planda çalışır

    await close_async_engine()  # SQLAlchemy async engine'i kapatır - yeni endpoint'ler bunu kullanacak
    print("[LIFESPAN] SQLAlchemy async engine kapatıldı")

# Konfigürasyonlar settings nesnesinden dinamik olarak çekiliyor, böylece kodun içinde herhangi bir yerde hardcoded değerler yok.
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan, 
)

# CORS ayarları dinamik hale getirildi
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins, 
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"], 
)

# API Router'ını ekle
app.include_router(router, prefix="/api")

@app.get("/", tags=["Systems"])
def health_check():
    return {"status": "API is online", "message": f"{settings.app_name} is working."}

# Çalıştırmak için:
#   uvicorn main:app --reload
#
# Swagger UI:
#   http://localhost:8000/docs