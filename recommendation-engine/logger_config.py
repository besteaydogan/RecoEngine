# logger_config.py - Uygulama genelinde loglama altyapısını yöneten modül.
# Bu modül, QueueListener tabanlı asenkron loglama sağlar.
# Log mesajları önce bir kuyruğa konur, ardından arka planda bir thread tarafından
# dosyaya ve konsola yazılır. Bu sayede uygulama performansı artar.

import logging                     # Python'un yerleşik loglama kütüphanesi
import queue                       # Kuyruk yapısı için (thread-safe)
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler
# QueueHandler: log mesajlarını kuyruğa koyar
# QueueListener: kuyruktan alıp dosya/konsola yazar
# RotatingFileHandler: dosya boyutu dolunca otomatik yedekler
import os                          # Dizin oluşturmak için

# Global değişkenler: listener thread'i ve log kuyruğu
_listener = None   # Arka planda çalışan QueueListener nesnesi (başlangıçta yok)
_log_queue = None  # Log mesajlarının bekleyeceği kuyruk (başlangıçta yok)

def init_logging():
    """
    Loglama sistemini başlatır.
    - logs/ dizinini oluşturur.
    - Kuyruk, formatter, handler'lar ve QueueListener'ı hazırlar.
    - Listener thread'ini başlatır.
    Bu fonksiyon uygulama başlangıcında (lifespan) bir kez çağrılmalıdır.
    """
    global _listener, _log_queue   # Fonksiyon içinde global değişkenleri değiştireceğiz

    # Log dosyalarının tutulacağı dizini oluştur (varsa hata verme)
    os.makedirs("logs", exist_ok=True)   # "logs" klasörü yoksa oluştur, varsa sessiz geç

    # Sınırsız boyutta thread-safe kuyruk oluştur (-1 = sınırsız)
    _log_queue = queue.Queue(-1)         # Kuyruğa sınırsız sayıda mesaj konabilir

    # Log mesajlarının biçimlendiricisi (zaman, seviye, logger adı, mesaj)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",   # Örn: 2025-04-19 12:00:00 [INFO] main: Uygulama başladı
        datefmt="%Y-%m-%d %H:%M:%S"      # Tarih-saat formatı: yıl-ay-gün saat:dakika:saniye
    )

    # Dosyaya yazacak handler: logs/app.log, 5 MB'ta döner, 5 yedek tutar, UTF-8 kodlamalı
    file_handler = RotatingFileHandler(
        "logs/app.log",                    # Dosya adı
        maxBytes=5 * 1024 * 1024,   # 5 megabayt (5*1024*1024 byte)
        backupCount=5,              # 5 adet yedek (app.log.1, app.log.2, ...)
        encoding="utf-8"            # Türkçe karakterler düzgün görünsün
    )
    file_handler.setFormatter(formatter)          # Bu handler yukarıdaki formatı kullansın
    file_handler.setLevel(logging.INFO)   # Dosyaya sadece INFO ve üstü yazılır (DEBUG yazılmaz)

    # Konsola (stdout) yazacak handler
    console_handler = logging.StreamHandler()     # Terminale yazdıran handler
    console_handler.setFormatter(formatter)       # Aynı formatı kullan
    console_handler.setLevel(logging.DEBUG)  # Konsola DEBUG ve üstü yazılır (en detaylı)

    # QueueListener: kuyruktan mesajları alıp handler'lara dağıtan arka plan thread'i
    _listener = QueueListener(
        _log_queue,                  # Hangi kuyruktan okuyacak
        file_handler,                # Dosyaya yazan handler
        console_handler,             # Konsola yazan handler
        respect_handler_level=True   # Her handler kendi seviyesine göre filtre uygulasın
    )
    _listener.start()                # Arka plan thread'ini başlat, mesajları işlemeye başlasın

def close_logging():
    """
    Loglama sistemini kapatır.
    - QueueListener'ı durdurur (thread'i temizler).
    - Uygulama kapanırken (lifespan) çağrılmalıdır.
    """
    global _listener
    if _listener:                    # Eğer listener varsa
        _listener.stop()             # Listener'ı durdur, kuyruktaki kalan mesajları işle
        _listener = None             # Artık listener yok

def get_logger(name: str) -> logging.Logger:
    """
    Verilen isimde bir logger nesnesi döndürür.
    Logger, QueueHandler kullanarak mesajları kuyruğa gönderir.
    Eğer init_logging() çağrılmamışsa, otomatik olarak başlatır (lazy initialization).
    """
    global _log_queue
    # Eğer log sistemi henüz başlatılmamışsa, başlat (geliştirme ortamında kolaylık)
    if _log_queue is None:           # Kuyruk yoksa log sistemi hiç başlamamış demek
        init_logging()               # O zaman başlat (otomatik)

    logger = logging.getLogger(name) # Python'un logger'ını al veya oluştur

    # Daha önce handler eklenmişse tekrar ekleme (çift loglamayı önle)
    if not logger.handlers:          # Eğer bu logger'a daha önce hiç handler eklenmemişse
        # QueueHandler: log mesajını hemen kuyruğa koyar (bloklamaz)
        queue_handler = QueueHandler(_log_queue)   # Kuyruğa mesaj gönderen handler
        logger.addHandler(queue_handler)           # Logger'a bu handler'ı ekle
        # Propagate False: root logger'a iletilmesin (çift log yazılmasın)
        logger.propagate = False     # Bu logger'daki mesajlar üst loglayıcılara gitmesin
        logger.setLevel(logging.DEBUG)   # Logger tüm seviyeleri kabul etsin (filtre handler'larda)

    return logger                    # Hazır logger'ı döndür