from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_pool, close_pool
from batch.etl import create_scheduler
from api.endpoints import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uygulama başlarken yapılacak işlemler
    init_pool()  # Veritabanı bağlantı havuzunu başlat
    scheduler = create_scheduler(mode="cron")  # ETL scheduler'ını oluştur
    #scheduler = create_scheduler(mode="interval")  # Test modu için: her 30 dakikada bir çalışır
    scheduler.start()  # Scheduler'ı başlat

    yield  # Uygulama çalışırken bu noktada kalır - API isteklerini karşılar, scheduler arka planda çalışır

    # Uygulama kapanırken yapılacak işlemler
    scheduler.shutdown()  # Scheduler'ı durdur
    close_pool()  # Veritabanı bağlantı havuzunu kapat

app = FastAPI(
    title="Recommendation Engine API",
    description="Gerçek zamanlı öneri motoru API'si",
    version="1.0.0",
    lifespan=lifespan, # Lifespan fonksiyonunu FastAPI'ye tanıt - uygulama yaşam döngüsünü yönetir
    )

# CORS Middleware - frontend'in farklı porttan API'ye erişebilmesi için
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Tüm origin'lerden izin ver
    allow_credentials=True,
    allow_methods=["*"],  # Tüm HTTP metodları izin ver
    allow_headers=["*"],  # Tüm HTTP header'lar izin ver
)

# API Router'ını ekle
app.include_router(router, prefix="/api")

@app.get("/")
def health_check():
    return {"status": "API is online", "message": "Recommendation Engine is working."}