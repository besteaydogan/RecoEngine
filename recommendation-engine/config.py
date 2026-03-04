# config.py - Uygulama ve Veritabanı Yapılandırması
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    # --- API ve Uygulama Ayarları ---
    app_name: str = "Recommendation Engine API"
    app_version: str = "1.1.0"
    
    # Frontend bağlantıları tarayıcı üzerinden yapıldığı için localhost kalabilir
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    redis_url: str = "redis://redis:6379/0"        # 'redis' servisine gider
    kafka_bootstrap_servers: str = "kafka:9092"    # 'kafka' servisine gider
    db_host: str = "postgres"                      # 'postgres' servisine gider

    # --- Veritabanı Ayarları ---
    # Bu değerleri otomatik olarak .env dosyasından okuyacaktır
    db_host: str
    db_name: str
    db_user: str
    db_pass: str
    db_port: int = 5432 # .env'de yoksa varsayılan olarak 5432 kullanır

    # Pydantic V2 için yeni yapılandırma yöntemi:
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore" # .env içinde burada tanımlanmayan başka değişkenler varsa hata vermez
    )

# main.py'nin aradığı 'settings' nesnesini burada oluşturuyoruz
settings = Settings()