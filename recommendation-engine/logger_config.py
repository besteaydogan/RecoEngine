# logger_config.py - Uygulama genelinde loglama altyapısını yöneten modül.
# Bu modül, QueueListener tabanlı asenkron loglama sağlar.
# Log mesajları önce bir kuyruğa konur, ardından arka planda bir thread tarafından
# dosyaya ve konsola yazılır. Bu sayede uygulama performansı artar.

import logging
import queue
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler
import os

# Global değişkenler: listener thread'i ve log kuyruğu
_listener = None
_log_queue = None

def init_logging():
    """
    Loglama sistemini başlatır.
    - logs/ dizinini oluşturur.
    - Kuyruk, formatter, handler'lar ve QueueListener'ı hazırlar.
    - Listener thread'ini başlatır.
    Bu fonksiyon uygulama başlangıcında (lifespan) bir kez çağrılmalıdır.
    """
    global _listener, _log_queue

    # Log dosyalarının tutulacağı dizini oluştur (varsa hata verme)
    os.makedirs("logs", exist_ok=True)

    # Sınırsız boyutta thread-safe kuyruk oluştur (-1 = sınırsız)
    _log_queue = queue.Queue(-1)

    # Log mesajlarının biçimlendiricisi (zaman, seviye, logger adı, mesaj)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Dosyaya yazacak handler: logs/app.log, 5 MB'ta döner, 5 yedek tutar, UTF-8 kodlamalı
    file_handler = RotatingFileHandler(
        "logs/app.log",
        maxBytes=5 * 1024 * 1024,   # 5 megabayt
        backupCount=5,              # 5 adet yedek (app.log.1, app.log.2, ...)
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)   # Dosyaya sadece INFO ve üstü yazılır

    # Konsola (stdout) yazacak handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)  # Konsola DEBUG ve üstü yazılır

    # QueueListener: kuyruktan mesajları alıp handler'lara dağıtan arka plan thread'i
    _listener = QueueListener(
        _log_queue,
        file_handler,
        console_handler,
        respect_handler_level=True   # Her handler kendi seviyesine göre filtre uygulasın
    )
    _listener.start()

def close_logging():
    """
    Loglama sistemini kapatır.
    - QueueListener'ı durdurur (thread'i temizler).
    - Uygulama kapanırken (lifespan) çağrılmalıdır.
    """
    global _listener
    if _listener:
        _listener.stop()       # Listener'ı durdur, kuyruktaki kalan mesajları işle
        _listener = None

def get_logger(name: str) -> logging.Logger:
    """
    Verilen isimde bir logger nesnesi döndürür.
    Logger, QueueHandler kullanarak mesajları kuyruğa gönderir.
    Eğer init_logging() çağrılmamışsa, otomatik olarak başlatır (lazy initialization).
    """
    global _log_queue
    # Eğer log sistemi henüz başlatılmamışsa, başlat (geliştirme ortamında kolaylık)
    if _log_queue is None:
        init_logging()

    logger = logging.getLogger(name)

    # Daha önce handler eklenmişse tekrar ekleme (çift loglamayı önle)
    if not logger.handlers:
        # QueueHandler: log mesajını hemen kuyruğa koyar (bloklamaz)
        queue_handler = QueueHandler(_log_queue)
        logger.addHandler(queue_handler)
        # Propagate False: root logger'a iletilmesin (çift log yazılmasın)
        logger.propagate = False
        logger.setLevel(logging.DEBUG)   # Logger tüm seviyeleri kabul etsin

    return logger