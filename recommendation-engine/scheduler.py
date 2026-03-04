# scheduler.py
import asyncio
# Bu fonksiyon, apscheduler'ı başlatır ve ETL görevlerini zamanlar
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from batch.etl import run_etl
from logger_config import setup_logger

# Loglama ayarı (scheduler çıktılarını görmek için)
log = setup_logger(__name__)

def create_scheduler(mode="cron", **kwargs) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    
    # Test modu: her 10 saniyede bir çalışacak şekilde ayarlıyoruz
    if mode == "cron":
            trigger = CronTrigger(hour=2, minute=0),  # Her gün saat 02:00'de çalışacak şekilde ayarlanır
            log.info("Scheduler cron modunda başlatıldı (her gün saat 02:00'de çalışacak)")
    else:
        minutes = kwargs.get("minutes", 30)
        seconds = kwargs.get("seconds", 0)
        trigger = IntervalTrigger(minutes=minutes, seconds=seconds)
        log.info(f"Scheduler test modunda başlatıldı (her {minutes} dakika {seconds} saniyede bir çalışacak)")

    scheduler.add_job(
        func=run_etl,
        trigger=trigger,
        name="ETL Job",
        replace_existing=True,  # aynı isimde bir job varsa üzerine yazar
        misfire_grace_time=300,  # eğer job zamanında çalışmazsa 300 saniye içinde çalıştırmaya çalışır, sonra vazgeçer
    )
    
    return scheduler

async def main():
    print("[SCHEDULER] Başlatılıyor...")
    
    # 1. Test modu için her 10 saniyede bir çalışacak şekilde oluşturuyoruz
    # Dikkat: seconds=10 parametresini gönderiyoruz
    scheduler = create_scheduler(mode="interval", seconds=10)
    
    # 2. Scheduler'ı başlat (Artık bir event loop içinde olduğumuz için hata vermeyecek)
    scheduler.start()
    
    log.info("[SCHEDULER] Çalışıyor. Durdurmak için Ctrl+C basın.")
    
    try:
        # 3. Uygulamayı asenkron olarak ayakta tut
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        log.info("[SCHEDULER] Durduruluyor...")
        scheduler.shutdown()

if __name__ == "__main__":
    # Python 3.7+ için standart asenkron başlatma yöntemi
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass