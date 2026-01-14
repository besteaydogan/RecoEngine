# main.py
from fastapi import FastAPI
from api.endpoints import router

# fastapi uygulamasını başlatıyoruz
app = FastAPI(title = "Recommendation Engine API")

# endpoints.py içindeki rotaları uygulamaya dahil ediyoruz
app.include_router(router)

# ana sayfa - health check
@app.get("/")
def read_root():
    return {"status": "API is online", "message": "Recommendation Engine is working."}