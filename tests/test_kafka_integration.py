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

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/data-db",
)
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

# user_views tablosundaki toplam satır sayısını döner
def get_db_count(user_id):
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM user_views WHERE user_id = %s;", (user_id,))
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
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda x: json.dumps(x).encode('utf-8')
        )
        producer.send('product-views', value=test_data).get(timeout=10)
        producer.close()

        print("\n[INFO] Kafka'ya test mesajı gönderildi. Consumer bekleniyor...")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and get_db_count(unique_test_id) == 0:
            time.sleep(0.5)

        assert get_db_count(unique_test_id) == 1
