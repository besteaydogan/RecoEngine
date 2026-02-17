# database.py
# Tüm veritabanı bağlantı yönetimi bu dosyada toplanmıştır.
#
# ─── NEDEN CONNECTION POOL? ───────────────────────────────────────────────────
#
#  ESKİ YÖNTEM (her istekte yeni bağlantı):
#
#    istek geldi → psycopg2.connect() → sorgu → conn.close()
#    istek geldi → psycopg2.connect() → sorgu → conn.close()
#    istek geldi → psycopg2.connect() → sorgu → conn.close()
#
#  Sorun: Her connect() çağrısı ~50-150ms sürer.
#  100 eş zamanlı kullanıcı = 100 ayrı bağlantı açma + kapama
#  PostgreSQL'in varsayılan limiti ~100 bağlantıdır → sistem kilitlenir.
#
#  YENİ YÖNTEM (connection pool):
#
#    Uygulama başlarken 5 bağlantı hazırlanır ve havuzda bekler.
#    istek geldi → havuzdan al  → sorgu → havuza geri koy
#    istek geldi → havuzdan al  → sorgu → havuza geri koy
#    (bağlantı hep açık, tekrar tekrar kurulmuyor)
#
#  Kazanım: ~50-150ms bağlantı süresi yok olur, sistem ölçeklenir.
#
# ─────────────────────────────────────────────────────────────────────────────

import os
from dotenv import load_dotenv
from pathlib import Path
import psycopg2
from psycopg2 import pool as pg_pool
import contextlib

# Bağlantı bilgileri .env dosyasında saklanır, güvenlik için kodun içine yazılmaz
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASS"),
    "port": os.getenv("DB_PORT")
}

# ── Pool Oluşturma ────────────────────────────────────────────────────────────
#
#  SimpleConnectionPool:
#    minconn=2  → uygulama başlarken 2 bağlantı hemen kurulur (hazırda bekler)
#    maxconn=10 → aynı anda en fazla 10 bağlantı açık olabilir
#
#  10'dan fazla eş zamanlı istek gelirse sırada bekler (kilitlenmez).
#
#  NOT: Bu nesne modül yüklendiğinde (import edildiğinde) bir kez oluşturulur.
#       Tüm uygulama boyunca tek bir pool nesnesi paylaşılır.

_pool: pg_pool.SimpleConnectionPool | None = None


def init_pool() -> None:
    """
    Uygulama başlarken (main.py'da lifespan içinde) bir kez çağrılır.
    Pool'u oluşturur ve global değişkene atar.
    """
    global _pool
    _pool = pg_pool.SimpleConnectionPool(
        minconn=2,
        maxconn=10,
        **DB_CONFIG,
    )
    print("[DB] Connection pool oluşturuldu (min=2, max=10)")


def close_pool() -> None:
    """
    Uygulama kapanırken (main.py'da lifespan içinde) çağrılır.
    Havuzdaki tüm bağlantıları temiz şekilde kapatır.
    """
    global _pool
    if _pool:
        _pool.closeall()
        print("[DB] Connection pool kapatıldı")


# ── Bağlantı Yönetimi: Context Manager ───────────────────────────────────────
#
#  @contextlib.contextmanager → "with" bloğuyla kullanılabilen fonksiyon yazar.
#
#  Kullanım (endpoints.py'da):
#
#    with get_db_connection() as conn:
#        cur = conn.cursor()
#        cur.execute("SELECT ...")
#        # with bloğu bitince conn otomatik havuza döner
#        # hata olsa da, olmasa da — finally garantisi
#
#  Neden bu pattern?
#    try/finally yazmayı her endpoint'te tekrarlamaktan kurtarır.
#    Bağlantıyı unutmak artık mümkün değil.

@contextlib.contextmanager
def get_db_connection():
    """
    Pool'dan bir bağlantı alır, kullandıktan sonra havuza geri koyar.

    Başarılı senaryo:  sorgu çalışır → conn havuza döner
    Hatalı senaryo:    exception fırlar → conn yine havuza döner (sızdırmaz)
    """
    if _pool is None:
        raise RuntimeError("Pool henüz başlatılmadı. init_pool() çağrıldı mı?")

    conn = _pool.getconn()          # havuzdan bir bağlantı al
    try:
        yield conn                  # endpoint koduna bağlantıyı teslim et
    except Exception:
        conn.rollback()             # hata varsa yarım işlemi geri al
        raise                       # hatayı yukarıya ilet (endpoint yakalar)
    finally:
        _pool.putconn(conn)         # her durumda bağlantıyı havuza geri koy