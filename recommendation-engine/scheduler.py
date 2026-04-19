# scheduler.py
# Bu modül, ETL işleminin zamanlanmış olarak çalışmasını sağlar.
# Test ortamında interval (ör. her 10 saniye), üretimde cron (her gün saat 02:00) modunda çalışabilir.

import asyncio                     # Asenkron kod çalıştırmak için (sleep, run vb.)
from apscheduler.schedulers.asyncio import AsyncIOScheduler   # Asenkron zamanlayıcı (arka planda işleri tetikler)
from apscheduler.triggers.cron import CronTrigger             # Belirli saat/gün/dakika'da çalıştıran tetikleyici
from apscheduler.triggers.interval import IntervalTrigger     # Belirli aralıklarla (saniye, dakika) çalıştıran tetikleyici
from batch.etl import run_etl                                 # ETL işlemini yapan asenkron fonksiyon
from logger_config import get_logger                          # Log yazmak için yardımcı fonksiyon

# Logger'ı al (modül adıyla)
log = get_logger(__name__)         # Bu dosyaya özel logger oluştur, mesajları "scheduler" etiketiyle logla

def create_scheduler(mode: str = "cron", **kwargs) -> AsyncIOScheduler:
    """
    Zamanlayıcı (scheduler) oluşturur ve ETL job'ını ekler.
    
    Parametreler:
        mode: "cron" (üretim, her gün saat 02:00) veya "interval" (test, periyodik)
        **kwargs: interval modunda 'minutes', 'seconds' gibi değerler
    """
    scheduler = AsyncIOScheduler()        # Yeni bir asenkron zamanlayıcı nesnesi oluştur
    
    # Seçilen moda göre trigger belirlenir
    if mode == "cron":
        # Üretim: her gün sabah 02:00'de çalışır
        trigger = CronTrigger(hour=2, minute=0)   # Tetikleyici: saat 2, dakika 0 (her gün)
        log.info("Scheduler cron modunda başlatıldı (her gün saat 02:00'de çalışacak)")
    else:
        # Test modu: interval ile (varsayılan: 1 dakika, ancak kwargs ile değişebilir)
        minutes = kwargs.get("minutes", 1)        # kwargs'tan "minutes" değerini al, yoksa 1 dakika
        seconds = kwargs.get("seconds", 0)        # kwargs'tan "seconds" değerini al, yoksa 0 saniye
        trigger = IntervalTrigger(minutes=minutes, seconds=seconds)  # Her (minutes:seconds) aralıkta tetikle
        log.info(f"Scheduler test modunda başlatıldı (her {minutes} dakika {seconds} saniyede bir çalışacak)")
    
    # ETL job'ını ekle
    scheduler.add_job(
        func=run_etl,                      # Çalıştırılacak asenkron fonksiyon (ETL işlemi)
        trigger=trigger,                   # Tetikleyici (cron veya interval)
        name="ETL Job",                    # Job adı (log ve yönetim için)
        replace_existing=True,             # Aynı isimde varsa üzerine yaz (çift eklemeyi önler)
        misfire_grace_time=300,            # Gecikmede 300 saniye içinde çalıştırmayı dene (5 dakika tolerans)
    )
    
    return scheduler                     # Hazırlanmış zamanlayıcıyı döndür

async def main():
    print("[SCHEDULER] Başlatılıyor...")
    
    # --- YENİ: Başlangıçta hemen bir kez ETL çalıştır ---
    print("[SCHEDULER] İlk ETL işlemi başlatılıyor...")
    try:
        await run_etl()                  # İlk ETL'yi hemen çalıştır (zamanlayıcıyı bekleme)
        print("[SCHEDULER] İlk ETL başarıyla tamamlandı.")
    except Exception as e:
        print(f"[SCHEDULER] İlk ETL hatası: {e} (zamanlanmış işler devam edecek)")
    # ----------------------------------------------------
    
    # Test modu: her 10 saniyede bir ETL çalıştır
    scheduler = create_scheduler(mode="interval", seconds=10, minutes=0)  # Her 10 saniyede bir çalışacak zamanlayıcı oluştur
    
    scheduler.start()                     # Zamanlayıcıyı başlat (arka planda işleri tetiklemeye başlasın)
    log.info("[SCHEDULER] Çalışıyor. Durdurmak için Ctrl+C basın.")
    
    try:
        while True:                       # Sonsuz döngü ile programı canlı tut
            await asyncio.sleep(1)        # 1 saniye bekle (CPU yormadan döngüde kal)
    except (KeyboardInterrupt, SystemExit):  # Kullanıcı Ctrl+C'ye basarsa veya sistem kapanırsa
        log.info("[SCHEDULER] Durduruluyor...")
        scheduler.shutdown()              # Zamanlayıcıyı durdur (tüm job'ları iptal et)
        log.info("[SCHEDULER] Durduruldu.")

if __name__ == "__main__":
    # Standart asyncio başlatma (Python 3.7+)
    try:
        asyncio.run(main())               # main() asenkron fonksiyonunu çalıştır
    except KeyboardInterrupt:
        # Kullanıcı Ctrl+C yaparsa sessizce çık (hata mesajı gösterme)
        pass