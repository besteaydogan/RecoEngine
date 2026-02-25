# config.py - Veritabanı bağlantısı ve yapılandırması
import os
from dotenv import load_dotenv
import psycopg2
from psycopg2 import pool as pg_pool
import contextlib

# .env dosyasını oku
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASS"),
    "port": os.getenv("DB_PORT"),
}
