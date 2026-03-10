# consumer.py
import asyncio
import json
from aiokafka import AIOKafkaConsumer
from sqlalchemy import text
from datetime import datetime

# async ve pooled db bağlantısı kullanılmalı
from database import async_engine
from config import settings
from logger_config import setup_logger

log = setup_logger(__name__)

# tablo yoksa python anında yaratır
async def setup_database():
    async with async_engine.begin() as conn:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS user_views (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(50) NOT NULL,
                product_id VARCHAR(50) NOT NULL,
                view_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        log.info("Veritabanı kontrolü: 'user_views' tablosu hazır.")

async def consume_messages():
    # kod başlamadan tabloyu garantiye alıyoruz
    await setup_database()

    while True:
        try:
            # AIOKafka ile asenkron kafka dinleyicisi
            consumer = AIOKafkaConsumer(
                "product-views",
                bootstrap_servers=settings.kafka_bootstrap_servers,
                auto_offset_reset="earliest",        
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                group_id="recommendation-engine-group",
            )
            await consumer.start()
            log.info("Kafka Consumer başlatıldı. 'product-views' topic'ini dinliyor...")

        
            # async_engine zaten kendi içinde bir connection pool yönetir
            async with async_engine.connect() as conn:
                async for message in consumer:
                    event = message.value

                    user_id = event.get("userid")
                    product_id = event.get("properties", {}).get("productid")
                    raw_date = event.get("timestamp") # Kafka'dan gelen metin (string) tarih

                    # --- KRİTİK TARİH DÖNÜŞÜMÜ ---
                    try:
                        # 'str' olan tarihi PostgreSQL'in anladığı 'datetime' objesine çeviriyoruz
                        view_date = datetime.fromisoformat(raw_date)
                    except:
                        view_date = datetime.now() # Hata olursa şu anki zamanı ver

                    # Mesaj boşsa atla
                    if not user_id or not product_id:
                        continue

                    # 4. VERİTABANINA KAYDETME (Sorgu)
                    insert_query = text("""
                        INSERT INTO user_views (user_id, product_id, view_date)
                        VALUES (:user_id, :product_id, :view_date)
                    """)

                    await conn.execute(
                        insert_query,
                        {
                            "user_id": user_id, 
                            "product_id": product_id, 
                            "view_date": view_date
                        }
                    )

                    # Kalıcı olarak kaydet
                    await conn.commit()
                    print(f"BAŞARILI! Veritabanına kaydedildi: {user_id} - {product_id}", flush=True) # flush=True anında ekrana basar

                    log.debug(f"Kaydedildi: Kullanıcı {user_id} -> Ürün {product_id} (view_date: {view_date})")

        except Exception as e:
            log.error(f"Kafka Consumer sırasında hata: {e}", exc_info=True)
            await asyncio.sleep(5)  # Hata durumunda kısa bir bekleme yaparak yeniden dene
        finally:
            try: await consumer.stop()
            except: pass
        
if __name__ == "__main__":
    # event loop'u başlat
    asyncio.run(consume_messages())