# config.py - Uygulama ve Veritabanı Yapılandırması
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

# Settings sınıfı BaseSettings'ten türetilir. 
class Settings(BaseSettings):
    # --- API ve Uygulama Ayarları ---
    app_name: str = "Recommendation Engine API"
    app_version: str = "1.1.0"
    
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    redis_url: str = "redis://redis:6379/0"
    kafka_bootstrap_servers: str = "kafka:9092"

    # --- Veritabanı Ayarları ---
    db_host: Optional[str] = None
    db_name: Optional[str] = None
    db_user: Optional[str] = None
    db_pass: Optional[str] = None
    db_port: int = 5432   

    # SettingsConfigDict, BaseSettings'e nasıl davranacağını söyler.
    model_config = SettingsConfigDict(
        env_file=".env",                
        env_file_encoding="utf-8",      
        extra="ignore"                  
    )

settings = Settings()
