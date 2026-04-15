# scheduler.py
# Bu modül, ETL işleminin zamanlanmış olarak çalışmasını sağlar.
# Test ortamında interval (ör. her 10 saniye), üretimde cron (her gün saat 02:00) modunda çalışabilir.

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from batch.etl import run_etl
from logger_config import get_logger      

# Logger'ı al (modül adıyla)
log = get_logger(__name__)

def create_scheduler(mode: str = "cron", **kwargs) -> AsyncIOScheduler:
    """
    Zamanlayıcı (scheduler) oluşturur ve ETL job'ını ekler.
    
    Parametreler:
        mode: "cron" (üretim, her gün saat 02:00) veya "interval" (test, periyodik)
        **kwargs: interval modunda 'minutes', 'seconds' gibi değerler
    """
    scheduler = AsyncIOScheduler()
    
    # Seçilen moda göre trigger belirlenir
    if mode == "cron":
        # Üretim: her gün sabah 02:00'de çalışır
        trigger = CronTrigger(hour=2, minute=0)
        log.info("Scheduler cron modunda başlatıldı (her gün saat 02:00'de çalışacak)")
    else:
        # Test modu: interval ile (varsayılan: 1 dakika, ancak kwargs ile değişebilir)
        minutes = kwargs.get("minutes", 1)
        seconds = kwargs.get("seconds", 0)
        trigger = IntervalTrigger(minutes=minutes, seconds=seconds)
        log.info(f"Scheduler test modunda başlatıldı (her {minutes} dakika {seconds} saniyede bir çalışacak)")
    
    # ETL job'ını ekle
    scheduler.add_job(
        func=run_etl,                      # Çalıştırılacak asenkron fonksiyon
        trigger=trigger,                   # Tetikleyici (cron veya interval)
        name="ETL Job",                    # Job adı (log ve yönetim için)
        replace_existing=True,             # Aynı isimde varsa üzerine yaz
        misfire_grace_time=300,            # Gecikmede 300 saniye içinde çalıştırmayı dene
    )
    
    return scheduler

async def main():
    """Ana asenkron fonksiyon: scheduler'ı başlatır ve çalışır durumda tutar."""
    print("[SCHEDULER] Başlatılıyor...")
    
    # Test modu: her 10 saniyede bir ETL çalıştır (saniyeyi doğru parametre olarak gönder)
    scheduler = create_scheduler(mode="interval", seconds=10, minutes=0)
    
    # Scheduler'ı başlat
    scheduler.start()
    log.info("[SCHEDULER] Çalışıyor. Durdurmak için Ctrl+C basın.")
    
    try:
        # Sonsuz döngü ile uygulamayı canlı tut (asyncio event loop'u çalışır)
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        log.info("[SCHEDULER] Durduruluyor...")
        scheduler.shutdown()
        log.info("[SCHEDULER] Durduruldu.")

if __name__ == "__main__":
    # Standart asyncio başlatma (Python 3.7+)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # Kullanıcı Ctrl+C yaparsa sessizce çık
        pass