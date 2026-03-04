# cache.py
import json
import redis.asyncio as redis
from config import settings
from logger_config import setup_logger

# logger'ı başlat
log = setup_logger(__name__)

# decode_responses=True, Redis'ten dönen byte'ları otomatik olarak string'e çevirir, böylece her seferinde decode etmek zorunda kalmazsınız
redis_client = redis.from_url(settings.redis_url, decode_responses=True)

async def get_cache(key: str) -> dict | list | None:
    try:
        data = await redis_client.get(key)
        if data:
            log.debug(f"[CACHE] Cache Hit: {key}")
            return json.loads(data)  # JSON string'ini Python dict veya listeye çevirir
        log.debug(f"[CACHE] Cache Miss: {key}")
        return None
    except Exception as e:
        log.error(f"Cache'ten veri alınırken hata: {e}")
        return None
    
async def set_cache(key: str, value: dict | list, expire: int = 3600) -> None:
    try:
        await redis_client.set(key, json.dumps(value), ex=expire)  # Python dict veya listeyi JSON string'ine çevirir ve Redis'e kaydeder
        log.debug(f"[CACHE] Cache Set: {key} (expire: {expire}s)")
    except Exception as e:
        log.error(f"Cache'e veri kaydedilirken hata: {e}")
