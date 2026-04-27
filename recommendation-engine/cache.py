# cache.py
# Tüm API ve ETL süreçleri bu modül üzerinden cache'e erişir.
import json                           
import redis.asyncio as redis         
from config import settings           
from logger_config import get_logger  

# Logger'ı al (modül adıyla)
log = get_logger(__name__)            
redis_client = redis.from_url(settings.redis_url, decode_responses=True)

# Cache alma fonksiyonu
async def get_cache(key: str) -> dict | list | None:
    """
    Belirtilen anahtara ait cache verisini döndürür.
    - Varsa: JSON string'i çözümlenir (dict/list) ve log'a "Cache Hit" yazılır.
    - Yoksa: None döner, "Cache Miss" log'lanır.
    """
    try:
        data = await redis_client.get(key)   
        if data:                             
            log.debug(f"[CACHE] Cache Hit: {key}")   
            return json.loads(data)          
        log.debug(f"[CACHE] Cache Miss: {key}")      
        return None                         
    except Exception as e:                   
        log.error(f"Cache'ten veri alınırken hata: {e}")   
        return None                          

# Cache setleme fonksiyonu
async def set_cache(key: str, value: dict | list, expire: int = 3600) -> None:
    """
    Verilen anahtar ve değeri JSON formatında Redis'e kaydeder.
    - expire: saniye cinsinden yaşam süresi (varsayılan 1 saat)
    """
    try:
        await redis_client.set(key, json.dumps(value), ex=expire)
        log.debug(f"[CACHE] Cache Set: {key} (expire: {expire}s)")  
    except Exception as e:                   
        log.error(f"Cache'e veri kaydedilirken hata: {e}")  

# Cache temizleme fonksiyonu (ETL tamamlandığında çağrılır)
async def delete_cache_pattern(pattern: str) -> int:
    """
    Belirtilen pattern'e uyan tüm anahtarları siler.
    Örn: delete_cache_pattern("bestsellers:*")
    Dönen değer: silinen anahtar sayısı.
    """
    try:
        deleted_count = 0                     
        async for key in redis_client.scan_iter(match=pattern):
            await redis_client.delete(key)    
            deleted_count += 1                
        log.info(f"[CACHE] Deleted {deleted_count} keys matching pattern: {pattern}")
        return deleted_count                 
    except Exception as e:                   
        log.error(f"Cache pattern silme hatası: {e}")
        return 0                             

async def get_redis_client():
    """Redis client örneğini döndürür (etl.py gibi modüllerin kullanımı için)."""
    return redis_client   