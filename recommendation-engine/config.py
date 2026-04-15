# config.py - Uygulama ve Veritabanı Yapılandırması

# Pydantic'in V2 sürümünden BaseSettings (ortam değişkenlerini/.env okuyup validate eden sınıf) ve SettingsConfigDict (yapılandırma modeli) import edilir
from pydantic_settings import BaseSettings, SettingsConfigDict
# CORS için izin verilen kökenler listesi tipinde kullanılacak
from typing import List

# Settings sınıfı BaseSettings'ten türetilir. Bu sayede:
# - Otomatik olarak ortam değişkenlerini ve .env dosyasını okur.
# - Tanımlanan alanlara tip kontrolü ve varsayılan değer ataması yapar.
class Settings(BaseSettings):
    # --- API ve Uygulama Ayarları ---
    # Uygulama adı: .env'de APP_NAME yoksa bu varsayılan değer kullanılır
    app_name: str = "Recommendation Engine API"
    # Uygulama versiyonu: .env'de APP_VERSION yoksa bu değer alınır
    app_version: str = "1.1.0"
    
    # Frontend bağlantıları tarayıcı üzerinden yapıldığı için localhost kalabilir
    # .env'de CORS_ORIGINS varsa (virgülle ayrılmış liste) onu ayrıştırır, yoksa varsayılan listeyi kullanır
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Redis bağlantı adresi: .env'de REDIS_URL yoksa bu varsayılan kullanılır (Docker'daki redis servisi)
    redis_url: str = "redis://redis:6379/0"
    # Kafka sunucu adresi: .env'de KAFKA_BOOTSTRAP_SERVERS yoksa bu varsayılan kullanılır (Docker'daki kafka servisi)
    kafka_bootstrap_servers: str = "kafka:9092"

    # --- Veritabanı Ayarları ---
    # Bu değerleri otomatik olarak .env dosyasından okuyacaktır.
    # Zorunlu alanlar: .env'de DB_HOST, DB_NAME, DB_USER, DB_PASS bulunmalıdır, aksi halde hata fırlatılır.
    db_host: str          # .env'deki DB_HOST değeri
    db_name: str          # .env'deki DB_NAME
    db_user: str          # .env'deki DB_USER
    db_pass: str          # .env'deki DB_PASS
    db_port: int = 5432   # .env'de DB_PORT varsa onu alır, yoksa 5432 (varsayılan PostgreSQL portu)

    # Pydantic V2 için yapılandırma modeli.
    # SettingsConfigDict, BaseSettings'e nasıl davranacağını söyler.
    model_config = SettingsConfigDict(
        env_file=".env",                # Bu dosyayı oku (çalışma dizinindeki .env)
        env_file_encoding="utf-8",      # Dosya karakter kodlaması UTF-8
        extra="ignore"                  # .env'de bu sınıfta tanımlanmamış değişken varsa onları yoksay, hata fırlatma
    )

# main.py'nin aradığı 'settings' nesnesini burada oluşturuyoruz.
# Bu nesne oluşturulurken Pydantic:
# 1) Sınıf içindeki varsayılan değerleri alır.
# 2) .env dosyasını okur, oradaki anahtarlarla (büyük harfli) eşleşen alanların değerlerini üzerine yazar.
# 3) Ortam değişkenlerini (os.environ) okur - bunlar .env'ye göre önceliklidir.
# 4) Tip dönüşümü yapar (örn. DB_PORT string gelirse int'e çevirir).
# 5) Varsayılan değeri olmayan ve hiçbir kaynakta bulunamayan alan varsa hata fırlatır.
settings = Settings()