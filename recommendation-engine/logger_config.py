# logger_config.py
import logging
import os
import queue
from logging.handlers import RotatingFileHandler, QueueHandler, QueueListener

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# sınırsız kuyruk oluştur
log_queue = queue.Queue(-1)

# handlers ayarla
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

file_handler = RotatingFileHandler(os.path.join(LOG_DIR, "app.log"), maxBytes=5*1024*1024, backupCount=5, encoding="utf-8")
file_handler.setFormatter(formatter)
file_handler.setLevel(logging.INFO)

# terminale yazan handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
console_handler.setLevel(logging.DEBUG)

# listener thread'i başlat
listener = QueueListener(log_queue, file_handler, console_handler, respect_handler_level=True)
listener.start()

def setup_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)

    if logger.hasHandlers():
        return logger  # zaten handler'ları varsa tekrar ekleme

    logger.setLevel(logging.DEBUG)  # tüm seviyeleri kabul et

    # logger'a doğrudan dosyayı değil, sadece kuyruğu ekle
    queue_handler = QueueHandler(log_queue)
    logger.addHandler(queue_handler)  # logları kuyruk üzerinden handler'lara gönder

    # root logger'a sıçramasını engelle yani çift log yazmayı engeller
    logger.propagate = False

    return logger