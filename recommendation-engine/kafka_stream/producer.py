# producer.py
import json
import os
from sqlalchemy import text

from config import settings
from logger_config import setup_logger

import time
from datetime import datetime
from kafka import KafkaProducer

log = setup_logger(__name__)

# producer-kafka göndericisini hazırla
def start_producer():
    print("Kafka Producer başlatılıyor...")
    log.info("Kafka Producer başlatılıyor...")
    try:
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
                event_data['timestamp'] = datetime.now().isoformat()  # Her mesaj için güncel zaman damgası ekle

                producer.send(topic_name, value=event_data)

                user = event_data.get('userid')
                product = event_data.get('properties', {}).get('productid')

                # debug seviyesinde logluyoruz ki terminali boğmasın
                log.debug(f"Mesaj gönderildi: Kullanıcı {user} -> Ürün {product}")

                time.sleep(1)  # Her mesaj arasında 1 saniye bekle

    except FileNotFoundError as e:
        print(f">>> [HATA] Kafka baglanamadi: {e}")
        log.error(f"product-views.json dosyası okunurken hata oluştu: {e}")
    except Exception as e:
        print(f">>> [HATA] Dongu sirasinda hata: {e}")
        log.error(f"Mesaj gönderilirken hata oluştu: {e}", exc_info=True)
    finally:
        producer.flush()  # Gönderilmeyen mesajları gönder
        producer.close()  # Producer'ı kapat
        log.info("Kafka Producer kapatıldı.")

if __name__ == "__main__":
    start_producer()

    # python -m kafka_stream.producer
    # python -m kafka_stream.consumer