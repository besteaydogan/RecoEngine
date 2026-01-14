# database.py
import psycopg2
from config import DB_CONFIG

# bu fonksiyon her çağırıldığında veritabanı ile yeni bir bağlantı kurulur
# bağlantı nesnesi (conn) döndürür
def get_db_connection():
    try:
        # config.py içindeki sözlüğü açarak (**) bağlantı kurar
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        # eğer veritabanı kapalıysa veya şifre yanlışsa hata okutur
        print(f"Veritabanı bağlantı hatası: {e}")
        return None