import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import time
from fastapi.testclient import TestClient
from main import app

# 1. FIXTURE - Client ve Veritabanı Başlatıcı ------------------------------------------------

# with kullanılarak Lifespan eventleri tetiklenir, yani init_pool() çalışır ve gerçek veritabanı kullanılır.
# db pool testler başlamadan önce başlatılır, testler bitince kapanır
# böylece her test için ayrı ayrı başlatıp kapatmak zorunda kalmayız
# scope="module" → bu fixture tüm testler boyunca bir kez çalışır, böylece her test için ayrı ayrı başlatıp kapatmak zorunda kalmayız

# with ile init_pool çalışır
# yield ile testler çalışır
# with bloğu bittiğinde close_pool çalışır
@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
# bu kod bize testlerin gerçek bir sunucu çalıştırmadan API'ye istek atmasını sağlar

# 2. FIXTURE - Seed Data ------------------------------------------------
# sample veri ekler, testler çalışır(setup), sonra temizler(teardown)
# setup-teardown mantığı
# başarısız olursa hatayı görmek için assert ekledik

# client dependency injection sağlar
@pytest.fixture(scope="module")
def seed_data(client):
    # setup
    r1 = client.post("/api/history", json={"user_id": "test-user-fixture", "product_id": "product-1"})
    r2 = client.post("/api/history", json={"user_id": "test-user-fixture", "product_id": "product-2"})
    
    time.sleep(0.1) # veritabanına yazılması için kısa bir süre bekleyelim

    # eğer seed data eklerken hata alıyorsak testleri durdurup hatayı görelim
    assert r1.status_code == 201, f"Seed data hatası: {r1.text}"
    assert r2.status_code == 201, f"Seed data hatası: {r2.text}"

    yield # setup ve teardown ayırdı

    # teardown
    # silinir çünkü gerçek db'yi kirletmesin
    client.delete("/api/history/test-user-fixture")

# 3. FIXTURE - Geçici Kullanıcı ------------------------------------------------
# her test için geçici kullanıcı oluşturur/siler
# delete testleri için kullanılır, çünkü delete işlemi geri alınamaz ve testler birbirini etkileyebilir
@pytest.fixture
def temp_user(client):
    user_id = "temp-user-for-test"
    # SİLME İŞLEMİ (Eğer önceki testten kaldıysa temizle)
    client.delete(f"/api/history/{user_id}")
    
    # ekle
    res = client.post("/api/history", json={"user_id": user_id, "product_id": "product-1"})
    assert res.status_code == 201, "Fixture: Veri eklenemedi!"
    
    time.sleep(1.5) # veritabanına yazılması için kısa bir süre bekleyelim
    yield user_id
    client.delete(f"/api/history/{user_id}")

# 4. TESTLER ------------------------------------------------

# --- Health Check (Root) ---

# API ayakta mı?
def test_read_root(client):
    response = client.get("/") 
    assert response.status_code == 200
    assert response.json() == {
        "status": "API is online",
        "message": "Recommendation Engine API is working."
    }

# --- Recommendations ---

# Happy Path: Bilinen bir kullanıcı için öneriler döner mi?
# verisi olan (seed_data ile eklenen) kullanıcı için öneri isteği atıyoruz, 200 OK dönmeli ve öneriler listesi gelmeli
def test_get_recommendations_success(client, seed_data):
    user_id = "test-user-fixture"
    response = client.get(f"/api/recommendations/{user_id}")
    
    # eğer 500 alırsak hatayı görelim
    assert response.status_code == 200, f"Hata Detayı: {response.text}"
    data = response.json()
    # dönen veri yapısının doğruluğunu kontrol ediyoruz
    assert "user_id" in data
    assert isinstance(data["recommendations"], list)

# edge case 
# hiç geçmişi olmayan bir kullanıcı için öneri isteği atarsak, 200 OK dönmeli ve boş öneri listesi gelmeli (veya fallback mekanizması çalışmalı) - sistem çökmemeli
def test_get_recommendations_fallback_for_unknown_user(client):
    user_id = "non-existent-user-xyz-999"
    response = client.get(f"/api/recommendations/{user_id}")
    assert response.status_code == 200
    assert len(response.json()["recommendations"]) >= 0

# validation testi
# veritabanına gitmeden API katmanında hata yakalanmalı
def test_get_recommendations_invalid_user_id_too_long(client):
    long_id = "u" * 51 
    response = client.get(f"/api/recommendations/{long_id}")
    assert response.status_code == 422 # unprocessable entity - validation hatası

# boundary testi
# tam 50 karakter kabul edilmeli
def test_get_recommendations_max_length_boundary(client):
    boundary_id = "u" * 50
    response = client.get(f"/api/recommendations/{boundary_id}")
    assert response.status_code == 200

# --- Latency Tests ---

# öneri alma süresi 200ms'den az olmalı 
def test_recommendation_latency(client):
    start = time.time()
    response = client.get("/api/recommendations/user-99")
    duration = (time.time() - start) * 1000 # milisaniyeye çevir

    assert response.status_code == 200
    # SLA kontrolü: öneri alma süresi 200ms'den az olmalı
    assert duration < 200

# history endpointi için performance testi - 200ms altında dönmeli
def test_history_get_latency(client):
    start = time.time()
    response = client.get("/api/history/user-99")
    duration = (time.time() - start) * 1000
    assert response.status_code == 200
    assert duration < 200

# --- History GET ---

def test_get_active_users(client, seed_data):
    response = client.get("/api/users")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(user["user_id"] == "test-user-fixture" for user in data["users"])

def test_get_active_users_invalid_limit(client):
    assert client.get("/api/users?limit=0").status_code == 422
    assert client.get("/api/users?limit=1001").status_code == 422

# verisi olan kullanıcının geçmişini kontrol et
def test_get_history_success(client, seed_data):
    user_id = "test-history-user"
    client.delete(f"/api/history/{user_id}")

    client.post("/api/history", json={"user_id": user_id, "product_id": "product-1"})
    time.sleep(1)

    response = client.get(f"/api/history/{user_id}")
    assert response.status_code == 200
    assert response.json()["total"] >= 1 # en az 1 kayıt olmalı

# pagination testi - limit=1 dediğimizde sadece 1 kayıt gelmeli.
def test_get_history_pagination(client, seed_data):
    response = client.get("/api/history/test-user-fixture?limit=1&offset=0")
    assert response.status_code == 200
    assert len(response.json()["records"]) <= 1

# edge case
# offset çok büyük verildiğinde boş liste dönmeli, hata değil
def test_get_history_pagination_out_of_range(client, seed_data):
    response = client.get("/api/history/test-user-fixture?limit=10&offset=9999")
    assert response.status_code == 200
    assert response.json()["records"] == []

# --- Validation Errors ---

# query parametreleri için validation testi - limit 1-100 arasında olmalı, offset negatif olamaz
def test_get_history_invalid_params(client):
    assert client.get("/api/history/u?limit=0").status_code == 422
    assert client.get("/api/history/u?limit=101").status_code == 422
    assert client.get("/api/history/u?offset=-1").status_code == 422

# --- History POST ---
# veri yazma

# create testi
# yeni veri ekle ve 201 Created al
def test_post_history_success(client):
    payload = {"user_id": "test-post-user", "product_id": "product-1"}
    response = client.post("/api/history", json=payload)
    
    # 500 Hatası alırsak sebebini görelim
    assert response.status_code == 201, f"POST başarısız: {response.text}"
    
    data = response.json()
    assert data["user_id"] == "test-post-user"
    # test verisini temizleyelim, çünkü gerçek db'yi kirletmemeliyiz
    client.delete("/api/history/test-post-user")

# validation testi - user_id ve product_id zorunlu, boş olamaz
# eksik veya hatalı json veri gönderildiğinde 422 Unprocessable Entity dönmeli
def test_post_history_bad_payload(client):
    assert client.post("/api/history", json={"user_id": "only"}).status_code == 422
    assert client.post("/api/history", json={}).status_code == 422

# --- History DELETE ---

# tüm geçmişi silme testi
def test_delete_history_success(client, temp_user):
    # temp_user zaten bir kayıt oluşturdu
    response = client.delete(f"/api/history/{temp_user}")
    assert response.status_code == 200
    assert response.json()["deleted_count"] >= 1

# olmayan kullanıcıyı silmeye çalışırsak 404 dönmeli
def test_delete_history_not_found(client):
    response = client.delete("/api/history/ghost-user-xyz")
    assert response.status_code == 404

# tek bir ürünü silme testi
def test_delete_single_view_success(client):
    user_id = "del-u"
    # önce doğrudan adresten temizle
    client.delete(f"/api/history/{user_id}") # önceki testten kalmış olabilir, temizleyelim

    # kaydet
    res = client.post(f"/api/history", json={"user_id": "del-u", "product_id": "product-1"})
    assert res.status_code == 201, "Veri eklenmedi!"

    time.sleep(1.2)

    # sil
    response = client.delete(f"/api/history/{user_id}/product-1")
    assert response.status_code == 200

# --- Bestsellers ---

# genel bestseller listesi testi
def test_get_bestsellers_general(client):
    response = client.get("/api/bestsellers")
    assert response.status_code == 200
    assert isinstance(response.json()["products"], list)

# kategori bazlı bestseller testi
def test_get_bestsellers_by_category(client):
    response = client.get("/api/bestsellers?category_id=Elektronik")
    assert response.status_code == 200

# edge case - olmayan kategori için boş liste dönmeli
def test_get_bestsellers_unknown(client):
    response = client.get("/api/bestsellers?category_id=Yok")
    assert response.status_code == 200
    assert response.json()["products"] == []

# --- Data Integrity ---

# öneri listesindeki ürünler benzersiz olmalı ve 10'dan fazla olmamalı
def test_recommendations_integrity(client, seed_data):
    data = client.get("/api/recommendations/test-user-fixture").json()
    recs = data["recommendations"]
    assert len(recs) <= 10

    # objelerin içinde sadece product_id'lerin benzersiz olduğunu kontrol edelim
    product_ids = [rec["product_id"] for rec in recs]
    assert len(product_ids) == len(set(product_ids)) # api aynı ürünü birden fazla önermemeli

# --- Security ---

# SQL Injection veya XSS gibi saldırı girişimlerine karşı API'nin 500 Internal Server Error vermemesi gerekir.
@pytest.mark.parametrize("malicious_input", ["' OR 1=1", "<script>"])
def test_security_inputs(client, malicious_input):
    # 500 dönmemeli (handled error veya 200/404 dönmeli)
    res = client.get(f"/api/recommendations/{malicious_input}")
    assert res.status_code != 500

# --- Error Handling ---

# yanlış HTTP method kullanıldığında 405 Method Not Allowed dönmeli
def test_wrong_method(client):
    # GET olan yere POST atarsak 405 Method Not Allowed
    assert client.post("/api/recommendations/u").status_code == 405 #  endpoint’i sadece GET metodunu kabul eder.

# olmayan endpoint'e istek atıldığında 404 Not Found dönmeli
def test_nonexistent_endpoint(client):
    assert client.get("/api/this-does-not-exist").status_code == 404

# python -m pytest tests/test_api.py -v
# bu komut bazı yüzdeler veriyor, bu yüzdeler testin ilerleme yüzdesini gösterir.

# coverage komutu
# python -m pytest --cov=. --cov-report=html -v
# pytest --cov=. --cov-report=html --cov-report=term -v
# *************************
# start htmlcov\index.html
