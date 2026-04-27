# producer.py
import json 
import os

from config import settings 
from logger_config import get_logger 

import time 
from datetime import datetime 
from kafka import KafkaProducer 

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
        producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        log.info("Kafka Producer başlatıldı.")
    except Exception as e:
        log.error(f"Kafka Producer başlatılırken hata: {e}")
        return   
    
    topic_name = "product-views"

    try:
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(BASE_DIR, "product-views.json")

        print(f">>> [DEBUG] Aranan dosya yolu: {json_path}")

        with open(json_path, "r") as file:
            for line in file:
                event_data = json.loads(line)
                event_data['timestamp'] = datetime.now().isoformat()

                producer.send(topic_name, value=event_data)

                user = event_data.get('userid')
                product = event_data.get('properties', {}).get('productid')

                log.debug(f"Mesaj gönderildi: Kullanıcı {user} -> Ürün {product}")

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

    # Çalıştırma komutları:
    #   python -m kafka_stream.producer
    #   python -m kafka_stream.consumer