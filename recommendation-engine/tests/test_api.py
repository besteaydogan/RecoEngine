import pytest
import time
from fastapi.testclient import TestClient # TestClient sınıfı, arka planda httpx kullanacak şekilde programlanmıştır
from main import app # ana uygulamanın içeriğini aktarıyoruz - fastapi

client = TestClient(app)

# Senaryo API-01: Sağlık Kontrolü
# ana sayfanın (health check) çalışıp çalışmadığını test eder - API ayakta mı?
def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "API is online", "message": "Recommendation Engine is working."}

# Senaryo API-02: Başarılı Öneri Sorgusu - Mevcut bir kullanıcı veri döndürüyor mu?
def test_get_recommendations_success():
    user_id = "user-99"
    response = client.get(f"/recommendations/{user_id}")

    assert response.status_code == 200
    data = response.json()


    # kontroller:
    assert "user_id" in data
    assert data["user_id"] == user_id
    assert "recommendations" in data
    assert isinstance(data["recommendations"], list) # öneriler liste tipinde mi?

# Senaryo API-03: Olmayan Kullanıcı - Sistem çökmeden boş liste dönüyor mu?
def test_get_recommendations_not_found():
    user_id = "non-existent-user-123"
    response = client.get(f"/recommendations/{user_id}")

    assert response.status_code == 200
    data = response.json()

    #ESKİ KOD
    # veritabanında olmayan kullanıcı için boş liste bekliyoruz
    # assert response.json()["recommendations"] == []

    # artık boş liste BEKLEMİYORUZ
    # sistemin bir 'yedek' (fallback) öneri listesi döndüğünü doğruluyoruz
    assert isinstance(data["recommendations"], list)
    assert len(data["recommendations"]) > 0 # liste boş değil, ürün var!

# Performans Testi (Latency)
# Senaryo PERF-01: Yanıt Süresi - API 200ms altında cevap veriyor mu?
def test_recommendation_latency():
    user_id = "user-99"

    start_time = time.time()
    response = client.get(f"/recommendations/{user_id}")
    end_time = time.time()

    duration_ms = (end_time - start_time) * 1000

    assert response.status_code == 200
    # 200 ms altı
    assert duration_ms < 200, f"API çok yavaş! Süre: {duration_ms: .2f}ms"
    print(f"\nResponse time: {duration_ms: .2f}ms")