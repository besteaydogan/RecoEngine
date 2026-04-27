## RecoPlorer — Kuruluş & Çalıştırma Kılavuzu

Gerçek zamanlı kişiselleştirilmiş ürün öneri motoru. Kafka stream'leri, PostgreSQL, Redis cache ve React frontend ile yapılmış.

* * *

### 🚀 Hızlı Başlangıç

#### Gereksinimler

-   **Docker & Docker Compose** (tüm hizmetler otomatik)
-   **Python 3.11+** (lokal geliştirme için)
-   **Node.js 18+** (frontend için)

* * *

### 📋 BACKEND KURULUMU

#### 1\. Ortam Hazırlama

bash

    # Proje klasörüne gir
    cd recommendation-engine
    
    # Python sanal ortamı oluştur (lokal geliştirme)
    python3 -m venv venv
    
    # Sanal ortamı etkinleştir
    # Linux/Mac:
    source venv/bin/activate
    # Windows:
    venv\Scripts\activate
    
    # Bağımlılıkları yükle
    pip install -r requirements.txt

#### 2\. Docker ile Altyapı Başlat

bash

    # Tüm servisleri başlat (Kafka, PostgreSQL, Redis, Consumer vb.)
    docker-compose up -d
    
    # Kontrol et (tüm servisler "healthy" olmalı)
    docker-compose ps
    
    # Logları takip et (opsiyonel)
    docker-compose logs -f api

**Erişim Noktaları:**

-   API: `http://localhost:8000`
-   API Docs (Swagger): `http://localhost:8000/docs`
-   PostgreSQL: `localhost:5432` (user: `postgres`, pass: `postgres`)
-   Redis: `localhost:6379`
-   Kafka: `localhost:9092`

#### 3\. Veritabanı Başlangıç Verisi (İsteğe Bağlı)

bash

    # Docker'daki PostgreSQL'e bağlan
    docker exec -it postgres psql -U postgres -d data-db
    
    # SQL schema otomatik oluşturulur, ancak örnek ürün verileri eklemek için:
    INSERT INTO products (product_id, category_id) VALUES 
      ('product-1', 'electronics'),
      ('product-2', 'books'),
      ('product-3', 'clothing');
    
    # Kontrol
    SELECT * FROM products;
    \q

#### 4\. Backend'i Lokal Çalıştır (Docker Yerine)

bash

    # .env dosyasını kontrol et (Docker compose ortamına göre ayarlanmış olmalı)
    cat .env
    
    # Terminal 1: API
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
    
    # Terminal 2: Kafka Consumer
    python -m consumer
    
    # Terminal 3: ETL Scheduler
    python scheduler.py
    
    # Terminal 4: Kafka Producer (test verileri için)
    python producer.py

* * *

### 🎨 FRONTEND KURULUMU

#### 1\. Bağımlılıkları Yükle

bash

    cd frontend2
    
    # Node bağımlılıkları
    npm install

#### 2\. Ortam Değişkenleri (.env.local)

bash

    # frontend2/.env.local oluştur
    VITE_API_URL=http://localhost:8000

#### 3\. Geliştirme Sunucusu Çalıştır

bash

    npm run dev
    
    # Tarayıcıda aç: http://localhost:5173

#### 4\. Production İçin Build

bash

    npm run build
    
    # Çıktı: dist/ klasöründe
    npm run preview  # Canlı ön-izleme

* * *

### 🔧 YAPILANDIRILMIŞ HİZMETLER

| Servis | Port | Durum | Kullanım |
| --- | --- | --- | --- |
| **API (FastAPI)** | 8000 | Backend | HTTP endpoint'leri |
| **Frontend (Vite)** | 5173 | Frontend | React arayüzü |
| **PostgreSQL** | 5432 | Database | Veri depolama |
| **Redis** | 6379 | Cache | Bestseller cache |
| **Kafka** | 9092 | Message Broker | Ürün görüntüleme akışı |
| **Consumer** | — | Background | Kafka mesajlarını işle |
| **ETL/Scheduler** | — | Background | En çok satanlar hesapla |

* * *

### 📊 BACKEND MIMARISI (KISACİK)

    ┌─────────────────────────────────────────────────┐
    │             FastAPI REST API                    │
    │  GET /recommendations/{user_id}                 │
    │  GET /history/{user_id}                         │
    │  POST /history  |  DELETE /history/...          │
    │  GET /bestsellers                               │
    └──────────────────────┬──────────────────────────┘
                           │ Depends(AsyncSession)
    ┌──────────────────────▼──────────────────────────┐
    │          crud.py (Repository Layer)             │
    │  • get_user_history()                           │
    │  • get_recommendations_by_categories()          │
    │  • get_bestsellers()                            │
    └──────────────────────┬──────────────────────────┘
                           │ ORM Queries
    ┌──────────────────────▼──────────────────────────┐
    │     SQLAlchemy ORM (orm_models.py)              │
    │  • Product  |  • UserView                       │
    │  • BestSellerGeneral  |  • BestSellerByCategory │
    └──────────────────────┬──────────────────────────┘
                           │
            ┌──────────────┼──────────────┐
            ▼              ▼              ▼
        PostgreSQL      Redis          Kafka
        (Veri)        (Cache)      (Stream)

#### Katman Sorumlulukları

-   **endpoints.py**: HTTP yönetimi (path, status code, validation)
-   **crud.py**: Veritabanı mantığı (SELECT, INSERT, DELETE)
-   **orm\_models.py**: Tablo tanımları (ORM sınıfları)
-   **cache.py**: Redis get/set işlemleri
-   **consumer.py**: Kafka mesajlarını DB'ye yaz
-   **etl.py**: En çok satanlar hesapla (batch)
-   **scheduler.py**: ETL'i zamanla (cron/interval)

* * *

### 🎯 FRONTEND MIMARISI (KISACİK)

    App.jsx (Ana state yönetimi)
    ├── HeroComponent
    │   └── MenuComponent (Navigasyon)
    │
    ├── UserRecommendationPanel
    │   └── ProductCard (Grid)  ← Geçmiş + Öneriler
    │
    ├── BestSellerTable
    │   └── pgAdmin görünüm     ← Global bestsellers
    │
    └── APITesterPanel
        └── Endpoint dokümantasyonu

#### Veri Akışı

javascript

    // 1. Kullanıcı "Göster" tuşuna basar
    const handleShow = async () => {
      // 2. İki API çağrısı paralel (Promise.all)
      const [historyRes, recoRes] = await Promise.all([
        fetch(`${baseUrl}/api/history/${userId}`),
        fetch(`${baseUrl}/api/recommendations/${userId}`)
      ]);
      
      // 3. Durumu güncelle → re-render
      setHistory(historyData.records);
      setRecommendations(recoData.recommendations);
    };

* * *

### 🧪 TESTLERİ ÇALIŞTUR

bash

    # Unit testleri (modeller)
    pytest test_unit_models.py -v
    
    # Integration testleri (API)
    pytest test_api.py -v
    
    # Kafka integration testi
    pytest test_kafka_integration.py -v
    
    # ETL testleri
    pytest test_etl.py -v
    
    # Tüm testleri çalıştır (coverage ile)
    pytest --cov=. --cov-report=html -v
    # HTML raporu: htmlcov/index.html

* * *

### 🐛 SIK SORUNLAR

#### "ConnectionRefusedError: PostgreSQL 5432"

bash

    # PostgreSQL container'ı hazır mı?
    docker-compose ps postgres
    
    # Restart et
    docker-compose restart postgres
    docker-compose logs postgres

#### "Kafka Connection Error"

bash

    # Kafka healthcheck çalışıyor mu?
    docker-compose logs kafka | grep -i health
    
    # Zookeeper'ı kontrol et
    docker-compose restart zookeeper kafka
    sleep 10
    docker-compose logs kafka

#### Frontend API'ye bağlanamıyor

bash

    # .env.local dosyasını kontrol et
    cat frontend2/.env.local
    
    # Doğru URL mi?
    VITE_API_URL=http://localhost:8000
    
    # Tarayıcı konsoluna bak (F12 → Network)
    # CORS hatası varsa, main.py'deki allow_origins kontrol et

#### "Address already in use" (port çakışması)

bash

    # Port 8000'i kullanan prosesi bul
    lsof -i :8000
    
    # Prosesi öldür (PID değiş)
    kill -9 <PID>
    
    # Veya Docker port'unu değiştir
    docker-compose.yml:
      api:
        ports:
          - "8001:8000"  # Host:Container

* * *

### 📝 TEMEL İŞ AKIŞI

#### 1️⃣ Ürün Görüntülendiğinde (Real-time)

    Kafka Producer → product-views.json okuyor
        ↓ (her 1 saniye)
    Kafka Topic: product-views
        ↓ (consumer async okur)
    PostgreSQL: user_views tablosu
        ↓ (endpoint)
    Frontend: görüntüleme geçmişine eklenir

#### 2️⃣ Öneriler Hesaplanırken (Batch)

    Scheduler (her gece 02:00 veya 10 saniye test modunda)
        ↓
    etl.py: orders + order_items JOIN
        ↓
    PostgreSQL: best_sellers_general & best_sellers_by_category
        ↓
    Redis: cache'i temizle (invalidation)
        ↓
    Sonraki API çağrısında taze veri

#### 3️⃣ Kullanıcı Öneri İstediğinde (API)

    GET /api/recommendations/{user_id}
        ↓
    1. Kullanıcının en çok görüntülediği 3 kategori bul
    2. O kategorilerin best-seller'larını al
    3. < 5 ürün varsa genel best-seller'lar ekle
    4. Yanıt döndür (10 ürün max)

* * *

### 🔐 GÜVENLİK & KONTROL

#### .env Dosyası (Gizli Tut)

bash

    # .env — bu dosyayı Git'e commit etme!
    DB_HOST=
    DB_NAME=
    DB_USER=
    DB_PASS=
    
    # .gitignore içine ekle
    echo ".env" >> .gitignore
    echo "venv/" >> .gitignore
    echo "node_modules/" >> .gitignore

#### CORS (Frontend-Backend İletişimi)

python

    # main.py
    CORS ayarı:
    cors_origins = ["http://localhost:3000", "http://localhost:5173"]
    
    # Production'da şunu değiştir:
    cors_origins = ["https://yourdomain.com"]

* * *

### 📦 DEPLOYMENT (Production)

#### Docker Kapsayıcıları Olarak Push Et

bash

    # Build images
    docker-compose build
    
    # Docker Hub'a push (kullanıcı adı değiş)
    docker tag api:latest yourusername/recoplorer-api:latest
    docker push yourusername/recoplorer-api:latest

#### AWS/Azure/Heroku'da Çalıştır

bash

    # docker-compose.yml'deki image'leri güncelledikten sonra
    docker-compose -f docker-compose.prod.yml up -d

* * *

### 📚 DOSYA YAPISI

    recoplorer/
    ├── backend/
    │   ├── main.py              # FastAPI entry point
    │   ├── config.py            # Ayarlar & ortam değişkenleri
    │   ├── database.py          # SQLAlchemy async engine
    │   ├── cache.py             # Redis operations
    │   ├── logger_config.py     # Loglama setup
    │   │
    │   ├── api/
    │   │   ├── endpoints.py     # HTTP routes
    │   │   ├── crud.py          # DB operations
    │   │   ├── models.py        # Pydantic schemas
    │   │   └── orm_models.py    # SQLAlchemy ORM
    │   │
    │   ├── batch/
    │   │   ├── etl.py           # Batch ETL
    │   │   └── scheduler.py     # APScheduler config
    │   │
    │   ├── kafka_stream/
    │   │   ├── producer.py      # Kafka producer
    │   │   └── consumer.py      # Kafka consumer
    │   │
    │   ├── tests/
    │   │   ├── test_api.py
    │   │   ├── test_etl.py
    │   │   ├── test_unit_models.py
    │   │   └── test_kafka_integration.py
    │   │
    │   ├── requirements.txt
    │   ├── .env
    │   └── Dockerfile
    │
    ├── frontend2/
    │   ├── src/
    │   │   ├── App.jsx
    │   │   ├── main.jsx
    │   │   ├── index.css
    │   │   ├── components/
    │   │   │   ├── layout/
    │   │   │   ├── dashboard/
    │   │   │   ├── shared/
    │   │   │   └── pages/
    │   │   └── assets/
    │   ├── package.json
    │   ├── vite.config.js
    │   ├── .env.local
    │   └── Dockerfile
    │
    ├── docker-compose.yml
    ├── Dockerfile
    └── README.md

* * *

### 🚦 Adım Adım Çalışma Sırası

bash

    # 1. Backend Docker setup
    docker-compose up -d
    
    # 2. Backend bağımlılıkları (lokal test için)
    source venv/bin/activate
    pip install -r requirements.txt
    
    # 3. API kontrolü
    curl http://localhost:8000/docs
    
    # 4. Frontend setup
    cd frontend2
    npm install
    npm run dev
    
    # 5. Tarayıcı
    # Backend: http://localhost:8000/docs
    # Frontend: http://localhost:5173

* * *

### 📞 Hızlı Referans Komutlar

bash

    # Logları canlı takip et
    docker-compose logs -f api
    
    # Container'a gir
    docker exec -it api bash
    
    # PostgreSQL CLI
    docker exec -it postgres psql -U postgres -d data-db
    
    # Redis CLI
    docker exec -it redis redis-cli
    
    # Servisleri durdur
    docker-compose down
    
    # Tüm veriyi sil (fresh start)
    docker-compose down -v
    docker-compose up -d

* * *

### ✅ Kontrol Listesi

-   [ ]  Docker kurulu (`docker --version`)
-   [ ]  Python 3.11+ kurulu (`python3 --version`)
-   [ ]  Node.js 18+ kurulu (`node --version`)
-   [ ]  Git klonu yapıldı
-   [ ]  `docker-compose up -d` başarıyla çalıştı
-   [ ]  `curl http://localhost:8000/docs` 200 döndü
-   [ ]  PostgreSQL container'ı healthy (`docker-compose ps`)
-   [ ]  Frontend `npm run dev` çalıştırıldı
-   [ ]  Tarayıcı `http://localhost:5173` açıldı
-   [ ]  Test edildiler (`pytest` veya manuel)

* * *

**Hazırsan, `docker-compose up -d` çalıştır ve başla! 🚀**
