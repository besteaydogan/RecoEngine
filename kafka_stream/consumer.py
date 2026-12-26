# consumer.py
# Kafka'dan 'product-views' topic'ini dinleyen asenkron consumer.
# Gelen mesajları ORM kullanarak veritabanına yazar.

import asyncio
import hashlib
import json
from datetime import datetime
from aiokafka import AIOKafkaConsumer, TopicPartition
from aiokafka.structs import ConsumerRecord
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from database import AsyncSessionLocal, async_engine
from config import settings
from logger_config import get_logger
from api.orm_models import Base, ProcessedKafkaEvent, UserView

log = get_logger(__name__)


async def setup_database():
    """Tabloları kontrol eder, yoksa oluşturur (ORM bazlı)."""
    async with async_engine.begin() as conn:
        await conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('recoengine-schema'))"))
        # run_sync ile senkron metadata.create_all asenkron ortamda çalıştırılır
        await conn.run_sync(Base.metadata.create_all)
        log.info("Veritabanı tabloları kontrol edildi/hazır.")


def event_key(message: ConsumerRecord, message_id: object) -> bytes:
    if isinstance(message_id, str) and message_id.strip():
        identity = f"messageid:{message_id.strip()}".encode("utf-8", errors="surrogatepass")
    else:
        # The same legacy record keeps its location, timestamp and body on redelivery.
        location = f"kafka:{message.topic}:{message.partition}:{message.offset}:{message.timestamp}:"
        identity = location.encode("utf-8") + message.value
    return hashlib.sha256(identity).digest()


async def process_message(session: AsyncSession, message: ConsumerRecord) -> None:
    try:
        event = json.loads(message.value)
        user_id = event["userid"]
        product_id = event["properties"]["productid"]
    except (ValueError, TypeError, KeyError):
        log.warning("Geçersiz Kafka mesajı atlandı.")
        return

    if not isinstance(user_id, str) or not user_id or not isinstance(product_id, str) or not product_id:
        log.warning("Kafka mesajında kullanıcı veya ürün kimliği eksik.")
        return

    raw_date = event.get("timestamp")
    try:
        view_date = datetime.fromisoformat(raw_date) if raw_date else datetime.now()
    except (TypeError, ValueError):
        log.warning("Geçersiz Kafka zaman damgası, şu anki zaman kullanılacak.")
        view_date = datetime.now()

    key = event_key(message, event.get("messageid"))
    # Both writes commit together. Keep the key after a history entry is deleted.
    async with session.begin():
        claim = (
            insert(ProcessedKafkaEvent)
            .values(event_key=key)
            .on_conflict_do_nothing(index_elements=[ProcessedKafkaEvent.event_key])
            .returning(ProcessedKafkaEvent.event_key)
        )
        if await session.scalar(claim) is None:
            log.debug("Daha önce işlenen Kafka mesajı atlandı.")
            return
        session.add(UserView(user_id=user_id, product_id=product_id, view_date=view_date))

    log.debug("Kafka mesajı PostgreSQL'e kaydedildi.")


async def consume_messages():
    """
    Kafka consumer ana döngüsü.
    - Tabloları hazırlar.
    - Her yeni mesajı UserView olarak ekler.
    - Mesaj işlendiğinde ilgili partition'ın offset'ini commit eder.
    """
    await setup_database()

    while True:
        consumer = None
        try:
            consumer = AIOKafkaConsumer(
                "product-views",
                bootstrap_servers=settings.kafka_bootstrap_servers,
                auto_offset_reset="earliest",
                group_id="recommendation-engine-group",
                enable_auto_commit=False,
            )
            await consumer.start()
            log.info("Kafka Consumer başlatıldı. 'product-views' topic'ini dinliyor...")

            async with AsyncSessionLocal() as session:
                async for message in consumer:
                    await process_message(session, message)
                    partition = TopicPartition(message.topic, message.partition)
                    await consumer.commit({partition: message.offset + 1})

        except Exception:
            log.exception("Kafka Consumer sırasında hata oluştu.")
        finally:
            if consumer is not None:
                await consumer.stop()
                log.info("Kafka Consumer durduruldu.")

        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(consume_messages())
