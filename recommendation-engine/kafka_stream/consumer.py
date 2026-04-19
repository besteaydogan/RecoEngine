# consumer.py
# Kafka'dan 'product-views' topic'ini dinleyen asenkron consumer.
# Gelen mesajları ORM kullanarak veritabanına yazar (toplu commit ile performans artırılır).

import asyncio
import json
from datetime import datetime
from aiokafka import AIOKafkaConsumer
from sqlalchemy.ext.asyncio import AsyncSession # Veritabanı asenkron oturum tipi (bu dosyada doğrudan kullanılmasa da tip belirtmek için)
from database import AsyncSessionLocal, async_engine
from config import settings
from logger_config import get_logger
from api.orm_models import UserView, Base

log = get_logger(__name__)


async def setup_database():
    """Tabloları kontrol eder, yoksa oluşturur (ORM bazlı)."""
    async with async_engine.begin() as conn:
        # run_sync ile senkron metadata.create_all asenkron ortamda çalıştırılır
        await conn.run_sync(Base.metadata.create_all)
        log.info("Veritabanı tabloları kontrol edildi/hazır.")


async def consume_messages():
    """
    Kafka consumer ana döngüsü.
    - Tabloları hazırlar.
    - Her mesajı ORM ile UserView olarak ekler.
    - Her 50 mesajda bir toplu commit yapar (batch commit).
    """
    await setup_database()

    while True:
        try:
            # AIOKafka ile asenkron kafka dinleyicisi
            consumer = AIOKafkaConsumer(
                "product-views",
                bootstrap_servers=settings.kafka_bootstrap_servers, # kafka adresi
                auto_offset_reset="earliest", # daha önce işlenmemiş mesajları da al       
                value_deserializer=lambda m: json.loads(m.decode("utf-8")), # byte -> dict
                group_id="recommendation-engine-group", # offset yönetimi için grup adı
            )
            await consumer.start()
            log.info("Kafka Consumer başlatıldı. 'product-views' topic'ini dinliyor...")

        
            # Tek bir session, toplu commit için kullanılacak
            async with AsyncSessionLocal() as session:
                batch_size = 0 # Kaç mesajın biriktiğini tutar
                async for message in consumer:
                    event = message.value
                    user_id = event.get("userid")
                    product_id = event.get("properties", {}).get("productid")
                    raw_date = event.get("timestamp")

                    # Eksik bilgi varsa bu mesajı atla
                    if not user_id or not product_id:
                        log.warning(f"Eksik alan: user_id={user_id}, product_id={product_id}")
                        continue

                    # Tarih dönüşümü (ISO formatından datetime'a)
                    try:
                        view_date = datetime.fromisoformat(raw_date) if raw_date else datetime.now()
                    except ValueError:
                        log.warning(f"Geçersiz tarih formatı: {raw_date}, şu anki zaman kullanılacak")
                        view_date = datetime.now()

                    # ORM ile yeni UserView kaydı oluştur
                    new_view = UserView(
                        user_id=user_id,
                        product_id=product_id,
                        view_date=view_date
                    )
                    session.add(new_view)
                    batch_size += 1

                    # Her 50 mesajda bir commit yap (toplu işlem, performans için)
                    if batch_size >= 50:
                        await session.commit()
                        log.debug(f"{batch_size} mesaj toplu olarak commit edildi.")
                        batch_size = 0

                # Döngü sona erdiğinde (normalde sonsuz, ama fallback) kalanları commit et
                if batch_size > 0:
                    await session.commit()
                    log.debug(f"Son {batch_size} mesaj commit edildi.")

        except Exception as e:
            log.error(f"Kafka Consumer sırasında hata: {e}", exc_info=True)
            await asyncio.sleep(5)  # Hata durumunda kısa bir bekleme yaparak yeniden dene
        finally:
            if consumer:
                await consumer.stop()
                log.info("Kafka Consumer durduruldu.")
        
if __name__ == "__main__":
    # event loop'u başlat
    asyncio.run(consume_messages())