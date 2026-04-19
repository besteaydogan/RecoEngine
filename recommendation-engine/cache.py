# cache.py
# Redis önbellek işlemlerini yönetir (get, set, pattern delete).
# Tüm API ve ETL süreçleri bu modül üzerinden cache'e erişir.

import json                           # JSON verilerini Python nesnesine çevirmek için
import redis.asyncio as redis         # Redis'in asenkron (async) sürümü, bekleyerek işlem yapar
from config import settings           # Uygulama ayarlarından Redis bağlantı adresini alır
from logger_config import get_logger  # Hata ve bilgi mesajlarını kaydetmek için log mekanizması

# Logger'ı al (modül adıyla)
log = get_logger(__name__)            # Bu dosyaya özel bir loglayıcı oluşturur, hataları yazar

# Redis bağlantısı (tek örnek - global)
# decode_responses=True → Redis'ten dönen byte'lar otomatik string'e çevrilir
redis_client = redis.from_url(settings.redis_url, decode_responses=True)
# Yukarıdaki satır: settings.redis_url adresindeki Redis sunucusuna bağlanır,
# gelen verileri direkt metin olarak okur (byte çevirmeye gerek yok)

async def get_cache(key: str) -> dict | list | None:
    """
    Belirtilen anahtara ait cache verisini döndürür.
    - Varsa: JSON string'i çözümlenir (dict/list) ve log'a "Cache Hit" yazılır.
    - Yoksa: None döner, "Cache Miss" log'lanır.
    """
    try:
        data = await redis_client.get(key)   # Redis'ten "key" adlı önbelleği ister (bekler)
        if data:                             # Eğer önbellekte böyle bir anahtar varsa
            log.debug(f"[CACHE] Cache Hit: {key}")   # Başarılı bulundu mesajı (detaylı log)
            return json.loads(data)          # JSON metnini (ör. '{"ürün":"elma"}') Python sözlüğüne çevir
        log.debug(f"[CACHE] Cache Miss: {key}")      # Önbellekte yok mesajı
        return None                          # Hiç veri yok anlamında None döndür
    except Exception as e:                   # Bağlantı hatası veya JSON bozuksa
        log.error(f"Cache'ten veri alınırken hata: {e}")   # Hatayı logla
        return None                          # Hata durumunda da None döndür (çökme)

async def set_cache(key: str, value: dict | list, expire: int = 3600) -> None:
    """
    Verilen anahtar ve değeri JSON formatında Redis'e kaydeder.
    - expire: saniye cinsinden yaşam süresi (varsayılan 1 saat)
    """
    try:
        await redis_client.set(key, json.dumps(value), ex=expire)
        # Yukarıdaki satır: "key" ismiyle, "value"yu JSON metnine çevirip Redis'e yazar,
        # ve "ex=expire" saniye sonra otomatik silinmesini sağlar.
        log.debug(f"[CACHE] Cache Set: {key} (expire: {expire}s)")  # Başarılı kayıt mesajı
    except Exception as e:                    # Redis yazma hatası olursa
        log.error(f"Cache'e veri kaydedilirken hata: {e}")  # Hatayı logla

async def delete_cache_pattern(pattern: str) -> int:
    """
    Belirtilen pattern'e uyan tüm anahtarları siler.
    Örn: delete_cache_pattern("bestsellers:*")
    Dönen değer: silinen anahtar sayısı.
    """
    try:
        deleted_count = 0                     # Silinen anahtar sayacı sıfır
        async for key in redis_client.scan_iter(match=pattern):
            # scan_iter: Redis'te "bestsellers:*" gibi desene uyan tüm anahtarları teker teker dolaşır
            await redis_client.delete(key)    # Bulunan anahtarı sil
            deleted_count += 1                # Sayacı bir artır
        log.info(f"[CACHE] Deleted {deleted_count} keys matching pattern: {pattern}")
        return deleted_count                  # Kaç tane silindiğini söyle
    except Exception as e:                    # Silme işlemi sırasında hata olursa
        log.error(f"Cache pattern silme hatası: {e}")
        return 0                              # Hiçbir şey silinemedi

# ETL işlemi için doğrudan redis_client kullanılabilir.
# Alternatif olarak aşağıdaki fonksiyon, mevcut client'ı döndürür (opsiyonel).
async def get_redis_client():
    """Redis client örneğini döndürür (etl.py gibi modüllerin kullanımı için)."""
    return redis_client   # Zaten oluşturulmuş olan bağlantı nesnesini verir, böylece tekrar bağlanmaya gerek kalmaz