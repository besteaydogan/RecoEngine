<<<<<<< HEAD
import os
from typing import Optional

class Settings:
    # Database
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "data-db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_VIEWS: str = "product-views"

settings = Settings()
=======
import os
from typing import Optional

class Settings:
    # Database
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "data-db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC_VIEWS: str = "product-views"

settings = Settings()
>>>>>>> feature-kafka
