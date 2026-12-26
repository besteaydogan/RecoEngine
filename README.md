# RecoEngine

RecoEngine; ürün görüntüleme event'lerini Kafka üzerinden işleyen, kullanıcı geçmişini PostgreSQL'de saklayan ve kişiselleştirilmiş öneriler ile en çok satan ürünleri FastAPI üzerinden sunan event-driven bir öneri sistemi çalışmasıdır.

Backend; Python, FastAPI, SQLAlchemy Async, PostgreSQL, Apache Kafka, Redis ve zamanlanmış ETL kullanır. Arayüz React, Vite, Zustand ve TanStack Query ile geliştirilmiştir. Tüm servisler Docker Compose ile birlikte çalıştırılabilir.

Bu proje bir portföy ve uçtan uca sistem demonstrasyonudur; formal bir performans benchmark'ı veya production-ready ürün olarak sunulmaz.

## Mimari

```text
React / Vite
     ↓ HTTP
FastAPI ← cache-aside → Redis
     ↓
SQLAlchemy Async
     ↓
PostgreSQL

Simulator / Producer
     ↓ product-views
Kafka
     ↓
Consumer
     ↓
PostgreSQL user_views

Scheduler
     ↓
ETL
     ↓
PostgreSQL bestseller tabloları
     ↓ cache invalidation
Redis
```

Ürün görüntüleme event'leri Kafka consumer tarafından `user_views` tablosuna yazılır. API; kullanıcı geçmişini, akışta görülen kullanıcıları, kişiselleştirilmiş önerileri ve ETL ile hesaplanan bestseller verilerini sunar. React arayüzü bu verileri görselleştirir.

## Hızlı Başlangıç

### Gereksinimler

- Docker ve Docker Compose
- Lokal geliştirme için Python 3.11+
- Frontend'i Docker dışında çalıştırmak için Node.js 20+

Repository'yi klonlayıp kök dizine geçin:

```bash
git clone https://github.com/besteaydogan/RecoEngine.git
cd RecoEngine
```

Normal stack'i başlatın:

```bash
docker compose up -d --build
docker compose ps
```

Faydalı log komutları:

```bash
docker compose logs -f api
docker compose logs -f consumer
docker compose logs -f etl
```

Uygulama adresleri:

```text
Frontend: http://localhost:5173
API:      http://localhost:8000
Swagger:  http://localhost:8000/docs
```

Normal başlangıçtaki `producer` servisi tek bir demo event'i gönderip kapanır. Bu nedenle `docker compose ps -a` çıktısında `producer` için `Exited (0)` görülmesi normaldir.

## Kafka Event Simulation

`product-views.json` simülasyon veri seti 100.000 ürün görüntüleme event'i ve 500 kullanıcı içerir. Simulator dosyayı satır satır okuyarak şu akışı çalıştırır:

```text
Simulator → Kafka → Consumer → PostgreSQL → FastAPI → React frontend
```

Simulator normal uygulama başlangıcına bağlı değildir; Docker Compose içindeki `simulation` profiliyle isteğe bağlı çalışır. Normal stack başladıktan sonra:

```bash
docker compose --profile simulation up -d --build --force-recreate simulator
docker compose logs -f simulator
```

Varsayılan `0.01` saniyelik event aralığı, verilerin arayüzde kademeli görünmesini sağlar. Dosyanın tamamının yayınlanması yaklaşık 17 dakika sürer; bu süre sistem throughput ölçümü değil, öncelikle simulator pacing ayarının sonucudur.

Frontend, PostgreSQL'e ulaşmış kullanıcıları yaklaşık iki saniyede bir `/api/users` üzerinden yeniler. Event'leri işlenen kullanıcılar **Akıştaki kullanıcılar** alanında seçilebilir hale gelir. Tam veri seti işlendiğinde 500 kullanıcının tamamı zamanla görünmelidir.

Simulator uçtan uca event akışını doğrulamak ve sistemi etkileşimli göstermek içindir; formal bir yük veya performans testi değildir.

### Hızlı Simülasyon

PowerShell:

```powershell
$env:PRODUCT_VIEW_INTERVAL_SECONDS="0"
$env:PRODUCT_VIEW_MAX_EVENTS="0"
$env:PRODUCT_VIEW_LOOP="false"

docker compose --profile simulation up -d --force-recreate simulator
```

| Değişken | Açıklama |
| --- | --- |
| `PRODUCT_VIEW_INTERVAL_SECONDS` | Event'ler arasındaki bekleme süresi. |
| `PRODUCT_VIEW_MAX_EVENTS` | Yayınlanacak en fazla event sayısı; `0` tüm dosya demektir. |
| `PRODUCT_VIEW_LOOP` | Dosya bitince yeniden başlayıp başlamayacağı; `false` tek çalıştırmadır. |

`PRODUCT_VIEW_LOOP=false` ile simülatör dosyayı tamamlayınca `Exited (0)` durumuna geçer. API, Kafka, PostgreSQL, Redis, consumer, ETL ve frontend servisleri çalışmaya devam eder. `PRODUCT_VIEW_LOOP=true` ile aynı `messageid` değerleri yeniden yayınlanır ve daha önce işlenen olaylar yeni geçmiş satırı oluşturmaz.

### Kafka olayları yeniden teslim edildiğinde

Consumer, `messageid` değerinden türetilen anahtarı `processed_kafka_events` tablosunda benzersiz tutar. Anahtarı ve `user_views` satırını aynı PostgreSQL transaction'ında yazar, ardından Kafka offset'ini onaylar. PostgreSQL commit'inden sonra offset onayı başarısız olursa, aynı olayı tekrar okumak yeni bir görüntüleme kaydı oluşturmaz. Ayrı görüntülemeler için farklı `messageid` değerleri kullanın.

`messageid` içermeyen eski mesajlarda anahtar, Kafka topic, partition, offset, zaman damgası ve mesaj içeriğinden türetilir. Bu yöntem aynı Kafka kaydının yeniden teslimini yakalar. Aynı içerik yeni bir Kafka kaydı olarak yayınlanacaksa, tekrarları farklı offset'ler arasında da yakalamak için kaynak üretici aynı `messageid` değerini göndermelidir.

Consumer başlangıçta `processed_kafka_events` tablosunu oluşturur. Yeni koruma bu sürümde işlenen olaylar için geçerlidir. Önceki sürümün geçmiş satırlarında olay kimliği tutulmadığından, eski satırlar bu tabloya geri doldurulmaz. Geçmiş API üzerinden silinse bile işlenmiş olay anahtarı saklanır, böylece gecikmiş bir Kafka tekrarı silinen satırı geri getirmez.

### Simülasyonu Gözlemleme

1. Normal Docker stack'ini başlatın.
2. `simulation` profiliyle simulator'ı başlatın.
3. `docker compose logs -f simulator` ile ilerlemeyi izleyin.
4. [http://localhost:5173](http://localhost:5173) adresini açın.
5. **Akıştaki kullanıcılar** listesinde kullanıcıların görünmesini bekleyin.
6. Bir kullanıcı seçerek gerçek ürün geçmişini ve önerilerini inceleyin.

Kullanıcılar ancak event'leri consumer tarafından PostgreSQL'e kaydedildikten sonra seçilebilir olur.

## Docker Servisleri

| Servis | Amaç |
| --- | --- |
| `frontend2` | React/Vite arayüzü |
| `api` | FastAPI REST API |
| `postgres` | Kalıcı ilişkisel veri deposu |
| `redis` | Bestseller response cache'i |
| `zookeeper` | Kafka koordinasyonu |
| `kafka` | Product-view event broker'ı |
| `consumer` | Kafka event'lerini PostgreSQL'e kaydeder |
| `producer` | Normal başlangıçta tek demo event'i yayınlar |
| `etl` | Bestseller hesaplamalarını zamanlar ve çalıştırır |
| `simulator` | İsteğe bağlı JSON event simülasyonu |

PostgreSQL ve Redis verileri sırasıyla `postgres_data` ve `redis_data` adlı Docker volume'larında saklanır. Mevcut scheduler başlangıçta ETL'yi bir kez çalıştırır, ardından Compose ortamında her 10 saniyede bir tekrarlar.

## API

| Metot | Endpoint | Amaç |
| --- | --- | --- |
| `GET` | `/` | Basit API sağlık kontrolü |
| `GET` | `/api/products` | Ürünleri sayfalı listeler |
| `GET` | `/api/products/{product_id}` | Tek ürünü getirir |
| `GET` | `/api/users` | Geçmişi bulunan aktif kullanıcıları listeler |
| `GET` | `/api/history/{user_id}` | Kullanıcı geçmişini getirir |
| `POST` | `/api/history` | Ürün görüntüleme kaydı ekler |
| `DELETE` | `/api/history/{user_id}` | Kullanıcının tüm geçmişini siler |
| `DELETE` | `/api/history/{user_id}/{product_id}` | Kullanıcıdan belirli ürün kayıtlarını siler |
| `GET` | `/api/recommendations/{user_id}` | Kişisel veya genel fallback önerileri döndürür |
| `GET` | `/api/bestsellers` | Genel bestseller listesini döndürür |
| `GET` | `/api/bestsellers?category_id=...` | Kategori bazlı bestseller listesini döndürür |

Parametreler, response şemaları ve canlı denemeler için [Swagger UI](http://localhost:8000/docs) kullanılabilir.

## Test ve Doğrulama

Backend bağımlılıklarını lokal ortamda kurduktan ve PostgreSQL, Kafka ile Redis bağlantılarını lokal adreslere yapılandırdıktan sonra:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

Aynı testleri çalışan Docker ortamında yürütmek için:

```bash
docker compose exec -T api python -m pytest -q
```

Kafka yeniden teslim testlerini tek başına çalıştırmak için `docker compose exec -T api python -m pytest -q tests/test_kafka_integration.py` komutunu kullanın.

Frontend:

```bash
cd frontend2
npm install
npm run lint
npm run build
cd ..
```

Compose doğrulaması:

```bash
docker compose config --quiet
docker compose --profile simulation config --quiet
docker compose build
docker compose up -d
docker compose ps
```

Mevcut testler; Pydantic modellerini, API başarı/hata ve doğrulama yollarını, PostgreSQL persistence işlemlerini, Kafka → consumer → PostgreSQL happy path'ini, scheduler oluşturma/yaşam döngüsünü ve ETL başarı/hata ile cache invalidation davranışını kapsar. Frontend lint/build ve kullanıcı seçimiyle tarayıcıdaki uçtan uca event görünümü de manuel olarak doğrulanmıştır.

## Önemli Teknik Kararlar

- **Kafka consumer:** Otomatik offset commit kapalıdır. Geçerli event önce PostgreSQL'e commit edilir, ardından Kafka offset'i commit edilir. Geçersiz JSON mesajları loglanıp atlanır.
- **PostgreSQL:** Uygulama verisi named Docker volume üzerinde tutulur.
- **Redis:** Bestseller endpoint'i bir saat TTL ile cache-aside kullanır; başarılı ETL sonrasında bestseller cache anahtarları temizlenir.
- **Simulator:** Normal başlangıcın toplu event üretimine bağlı olmaması için ayrı `simulation` profilindedir ve varsayılan olarak dosyayı bir kez işler.

## Bilinen Sınırlamalar / Sonraki İyileştirmeler

- Python dependency sürümleri `requirements.txt` içinde henüz sabitlenmemiş ve lock dosyası kullanılmıyor.
- Kafka event'lerinde idempotency anahtarı veya event key bulunmuyor; redelivery aynı görüntülemenin birden fazla kez kaydedilmesine neden olabilir.
- ETL hataları loglanıyor ancak scheduler'a yeniden iletilmiyor; job durum takibi geliştirilebilir.
- Artık ilk 10'a girmeyen eski ürünler bestseller tablolarından açıkça temizlenmediği için stale satırlar kalabilir.
- Proje, başlangıç ürün/sipariş verilerini sağlayan `mvchub/postgres:13` imajına bağlıdır.
- FastAPI/TestClient ve Kafka dependency'lerinden gelen deprecation uyarıları test çıktısında devam etmektedir.

## Proje Yapısı

```text
RecoEngine/
├── api/                 # FastAPI rotaları, CRUD ve modeller
├── batch/               # Bestseller ETL
├── frontend2/           # React/Vite uygulaması
├── kafka_stream/        # Producer, simulator ve consumer
├── tests/               # Python testleri
├── .dockerignore
├── .gitignore
├── cache.py             # Redis cache entegrasyonu
├── config.py            # Uygulama ayarları
├── database.py          # Async SQLAlchemy kurulumu
├── docker-compose.yml   # Full-stack orkestrasyon
├── Dockerfile           # Python servis imajı
├── logger_config.py     # Uygulama loglama ayarları
├── main.py              # FastAPI giriş noktası
├── product-views.json   # Simülasyon veri seti
├── requirements.txt
├── scheduler.py         # ETL zamanlama
└── README.md
```
