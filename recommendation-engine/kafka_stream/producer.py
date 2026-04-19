# producer.py
import json # JSON verilerini (string <-> dict) dönüştürmek için
import os

from config import settings # Uygulama ayarları (Kafka adresi vb.) config.py'den gelir
from logger_config import get_logger 

import time # Mesajlar arasında beklemek için (time.sleep)
from datetime import datetime # Güncel zaman damgası eklemek için
from kafka import KafkaProducer # kütüphane

log = get_logger(__name__)

def start_producer():
    """
    Kafka producer'ı başlatır, 'product-views.json' dosyasını satır satır okur,
    her satırdaki JSON nesnesine güncel timestamp ekleyerek Kafka'ya gönderir.
    """
    print("Kafka Producer başlatılıyor...")
    log.info("Kafka Producer başlatılıyor...")
    
    try:
        # KafkaProducer nesnesi oluştur
        # bootstrap_servers: Kafka broker adresi (config'den alınır)
        # value_serializer: Python dict'ini JSON string'e çevirip UTF-8 encode eder
        producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        log.info("Kafka Producer başlatıldı.")
    except Exception as e:
        log.error(f"Kafka Producer başlatılırken hata: {e}")
        return   # Producer oluşmazsa fonksiyondan çık
    
    topic_name = "product-views"

    try:
        # Bu script'in bulunduğu dizinin mutlak yolunu al
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        # JSON dosyasının tam yolunu oluştur (producer.py ile aynı dizinde olmalı)
        json_path = os.path.join(BASE_DIR, "product-views.json")

        print(f">>> [DEBUG] Aranan dosya yolu: {json_path}")

        # Dosyayı aç ve satır satır oku (her satır bir JSON nesnesi içerir)
        with open(json_path, "r") as file:
            for line in file:
                # Satırdaki JSON string'ini Python dict'ine dönüştür
                event_data = json.loads(line)
                # Her mesaja güncel zaman damgası ekle (ISO formatında)
                event_data['timestamp'] = datetime.now().isoformat()

                # Mesajı Kafka topic'ine gönder
                producer.send(topic_name, value=event_data)

                # Debug için kullanıcı ve ürün bilgilerini al
                user = event_data.get('userid')
                product = event_data.get('properties', {}).get('productid')

                log.debug(f"Mesaj gönderildi: Kullanıcı {user} -> Ürün {product}")

                # Her mesaj arasında 1 saniye bekle (yoğunluk yaratmamak için)
                time.sleep(1)

    except FileNotFoundError as e:
        print(f">>> [HATA] Dosya bulunamadı: {e}")
        log.error(f"product-views.json dosyası okunurken hata oluştu: {e}")
    except Exception as e:
        print(f">>> [HATA] Döngü sırasında hata: {e}")
        log.error(f"Mesaj gönderilirken hata oluştu: {e}", exc_info=True)
    finally:
        # Buffer'da kalan tüm mesajların gönderilmesini bekle - bazı mesajların kaybolmasını engellemek için
        producer.flush()
        # Producer'ı kapat (kaynakları serbest bırak)
        producer.close()
        log.info("Kafka Producer kapatıldı.")

if __name__ == "__main__":
    # Script doğrudan çalıştırıldığında producer'ı başlat
    start_producer()

    # Çalıştırma komutları (örnek):
    #   python -m kafka_stream.producer
    #   python -m kafka_stream.consumer