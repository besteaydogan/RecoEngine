import sys
import os

# 1. Kendi yerel klasörümüzün yolunu buluyoruz
local_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 2. Python'un arama listesini temizliyoruz: 
# İçinde projenin olduğu tüm yolları listeden siliyoruz ki kütüphaneye gitsin.
sys.path = [p for p in sys.path if os.path.abspath(p) != local_path]

# 3. ŞİMDİ import et (Artık mecburen gerçek kütüphaneyi bulacak)
from kafka import KafkaProducer

# 4. Import bittikten sonra kendi kodlarımızı çalıştırmak için yolu geri ekle
sys.path.append(local_path)

import pytest
import time
import json
import psycopg2

# veritabanı bağlantı bilgileri
DB_CONFIG = {
    "host": "localhost",
    "database": "data-db",
    "user": "postgres",
    "password": "postgres",
    "port": "5432"
}

# user_views tablosundaki toplam satır sayısını döner
def get_db_count():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM user_views;")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count

def test_kafka_to_postgres_integration():
        # Benzersiz bir ID oluştur (her testte farklı olsun)
        unique_test_id = f"test_user_{int(time.time())}"
        
        test_data = {
            "userid": unique_test_id, # BENZERSİZ ID
            "properties": {
                "productid": "product_999"
            },
            "timestamp": "2024-05-20 10:00:00"
        }

        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda x: json.dumps(x).encode('utf-8')
        )
        producer.send('product-views', value=test_data)
        producer.flush()

        print("\n[INFO] Kafka'ya test mesajı gönderildi. Consumer bekleniyor...")
        time.sleep(3) # Consumer'a zaman tanı

        # Doğrulama: Satır saymak yerine bu spesifik kullanıcıyı veritabanında ara!
        # db_session veya engine ile "SELECT count(*) FROM user_views WHERE user_id = unique_test_id"
        # yapıp count'un 1 olup olmadığına bakmalısın. Eğer doğrudan db bağlantın yoksa API üzerinden test et:
        
    