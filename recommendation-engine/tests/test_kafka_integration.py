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

# kafka'ya mesaj gönderildiğinde DB'ye yazlıp yazılmadığını test eder
def test_kafka_to_postgres_integration():
    
    # başlangıçtaki satır sayısını al
    initial_count = get_db_count()
    
    # kafka'ya sahte bir etkileşim mesajı gönder
    producer = KafkaProducer(
        bootstrap_servers = ['localhost:9092'],
        value_serializer = lambda x: json.dumps(x).encode('utf-8') # python sözlüğünü test_data-> metin(string) formatına çevirir
        # lambda anonim fonksiyon - bir kısayoldur
        # def benim_donusturucum(x):
        #   return json.dumps(x).encode('utf-8)
        # her mesaj gönderdiğimde şu işlemi uygula
        # lambda -> json to bytes
    )
    
    # DEĞİŞTİ
    # gerçek kullanıcıların verilerini bozmamak için sahte ama sistemin beklediği formatta(json) veri üretiriz
    # Test dosyasındaki test_data kısmını bununla değiştir:
    test_data = {
        "userid": "test_user_123", # 'user_id' değil, 'userid'
        "properties": {
            "productid": "product_999" # 'product_id' değil, properties içinde 'productid'
        },
        "timestamp": "2024-05-20 10:00:00" # Consumer bunu bekliyor
    }
    
    producer.send('product-views', value = test_data)
    producer.flush() # mesajın gittiğinden emin ol
    
    print("\n[INFO] Kafka'ya test mesajı gönderildi. Consumer'ın işlemesi bekleniyor...")
    
    # bekleme - consumer'ın mesajı alıp DB'ye yazması için zaman tanı)
    # gerçek zamanlı sistemlerde bu işlem birkaç milisaniye sürse de test için 3 saniye idealdir
    # eğer sleep koymazsak, test kodu veriyi gönderir göndermez veritabanını kontrol eder
    # veri henüz yolda olduğu için db'de göremez ve test "hatalı" failed sonucunu verir
    # consumer'a işini bitirmesi için zaman tanıyoruz
    time.sleep(3)
    
    # son satır sayısını al ve karşılaştır
    final_count = get_db_count()
    
    print(f"[DEBUG] Önceki Satır: {initial_count}, Sonraki Satır: {final_count}")
    
    # doğrulama: satır sayısı 1 artmış olmalı
    assert final_count == initial_count + 1, "HATA: Kafka mesajı veritabanına ulaşmadı!"