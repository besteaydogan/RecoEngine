# producer.py
import json
import os
import time
from datetime import datetime
from pathlib import Path

from kafka import KafkaProducer

from config import settings
from logger_config import get_logger

log = get_logger(__name__)

def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


def _default_json_path() -> Path:
    return Path(__file__).resolve().parent.parent / "product-views.json"


def _iter_file_events(json_path: Path):
    with json_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                log.warning(f"Satır {line_number} geçersiz JSON olduğu için atlandı: {exc}")
                continue

            user_id = event.get("userid")
            product_id = event.get("properties", {}).get("productid")
            if not user_id or not product_id:
                log.warning(f"Satır {line_number} zorunlu alanları içermediği için atlandı.")
                continue
            yield event


def start_producer():
    """Tek bir olayı veya product-views.json dosyasını Kafka'ya gönderir."""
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

    topic_name = os.getenv("KAFKA_TOPIC", "product-views")
    mode = os.getenv("PRODUCER_MODE", "single").lower()
    interval = max(0.0, float(os.getenv("PRODUCT_VIEW_INTERVAL_SECONDS", "0")))
    max_events = max(0, int(os.getenv("PRODUCT_VIEW_MAX_EVENTS", "0")))
    loop_file = _env_bool("PRODUCT_VIEW_LOOP")
    sent_count = 0

    try:
        inline_event = os.getenv("PRODUCT_VIEW_EVENT")
        if mode == "single":
            if not inline_event:
                raise ValueError("single modu için PRODUCT_VIEW_EVENT gerekli.")
            event_sources = [[json.loads(inline_event)]]
        elif mode == "file":
            json_path = Path(os.getenv("PRODUCT_VIEW_FILE", str(_default_json_path())))
            log.info(
                f"JSON akışı başlatıldı: {json_path} "
                f"(interval={interval}s, loop={loop_file})"
            )
            event_sources = iter(lambda: _iter_file_events(json_path), None)
        else:
            raise ValueError(f"Desteklenmeyen PRODUCER_MODE: {mode}")

        for events in event_sources:
            for event_data in events:
                event_data["timestamp"] = datetime.now().astimezone().isoformat()
                producer.send(topic_name, value=event_data)
                sent_count += 1

                if sent_count == 1 or sent_count % 1000 == 0:
                    log.info(f"{sent_count} product-view event'i Kafka'ya gönderildi.")
                if max_events and sent_count >= max_events:
                    break
                if interval:
                    time.sleep(interval)

            if max_events and sent_count >= max_events:
                break
            if mode != "file" or not loop_file:
                break

    except FileNotFoundError as e:
        log.error(f"product-views.json bulunamadı: {e}")
    except Exception as e:
        log.error(f"Mesaj gönderilirken hata oluştu: {e}", exc_info=True)
    finally:
        producer.flush()
        producer.close()
        log.info(f"Kafka Producer kapatıldı. Toplam gönderilen event: {sent_count}")

if __name__ == "__main__":
    # Script doğrudan çalıştırıldığında producer'ı başlat
    start_producer()

    # Çalıştırma komutları:
    #   python -m kafka_stream.producer
    #   python -m kafka_stream.consumer
