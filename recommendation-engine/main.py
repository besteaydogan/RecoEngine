<<<<<<< HEAD
# main.py - DÜZELTİLMİŞ VERSİYON
from fastapi import FastAPI
from api.endpoints import router as api_router
import uvicorn
from config import settings

app = FastAPI(
    title="Recommendation Engine API",
    description="Real-time recommendation engine for e-commerce",
    version="1.0.0"
)

# API rotalarını ekle
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "message": "🎯 Recommendation Engine API",
        "status": "running",
        "endpoints": {
            "browsing_history": "GET /api/v1/users/{user_id}/history",
            "delete_history": "DELETE /api/v1/users/{user_id}/history/{product_id}",
            "recommendations": "GET /api/v1/users/{user_id}/recommendations"
        },
        "docs": "http://localhost:8000/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "recommendation-api"}

# BU KISMI DEĞİŞTİR:
if __name__ == "__main__":
    print("🚀 Recommendation Engine API başlatılıyor...")
    print(f"📡 URL: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"📚 Docs: http://{settings.API_HOST}:{settings.API_PORT}/docs")
    
    # ESKİ: uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT, reload=True)
    # YENİ: Application'ı string olarak ver
=======
# main.py - DÜZELTİLMİŞ VERSİYON
from fastapi import FastAPI
from api.endpoints import router as api_router
import uvicorn
from config import settings

app = FastAPI(
    title="Recommendation Engine API",
    description="Real-time recommendation engine for e-commerce",
    version="1.0.0"
)

# API rotalarını ekle
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "message": "Recommendation Engine API",
        "status": "running",
        "endpoints": {
            "browsing_history": "GET /api/v1/users/{user_id}/history",
            "delete_history": "DELETE /api/v1/users/{user_id}/history/{product_id}",
            "recommendations": "GET /api/v1/users/{user_id}/recommendations"
        },
        "docs": "http://localhost:8000/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "recommendation-api"}

# BU KISMI DEĞİŞTİR:
if __name__ == "__main__":
    print("Recommendation Engine API başlatılıyor...")
    print(f"URL: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"Docs: http://{settings.API_HOST}:{settings.API_PORT}/docs")
    
    # ESKİ: uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT, reload=True)
    # YENİ: Application'ı string olarak ver
>>>>>>> feature-kafka
    uvicorn.run("main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)