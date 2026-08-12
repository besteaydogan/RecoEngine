# tests/test_etl.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent)) # test dosyası çalıştırıldığında projenin ana dizinini Python modül arama yoluna eklemek

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, ANY
from batch.etl import run_etl


# ─── YARDIMCI: async generator mock ────────────────────────────────────────────
# Sorun: redis_client.scan_iter() → "async for" ile kullanılıyor.
# "async for" döngüsü __aiter__ ve __anext__ protokolü bekler.
# Düz AsyncMock veya MagicMock bunu karşılamaz → 'got coroutine' hatası.
# Çözüm: gerçek bir async generator fonksiyonu tanımlayıp mock'a bağlamak.
async def async_iter(items):
    """Verilen listeyi async generator olarak yield eder."""
    for item in items:
        yield item
# normal bir listeyi (async generator) çevirir

# ─── TEST 1: Başarılı ETL akışı ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_run_etl_success():
    mock_conn = MagicMock()

    # DÜZELTME 1: run_sync → await conn.run_sync(...) şeklinde çağrılıyor.
    # MagicMock awaitable değildir → AsyncMock olmalı.
    mock_conn.run_sync = AsyncMock()

    # execute zaten AsyncMock → await conn.execute(...) için doğru
    mock_conn.execute = AsyncMock()

    # async with async_engine.begin() as conn: → aenter/aexit gerekli
    mock_begin = AsyncMock()
    mock_begin.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_begin.__aexit__ = AsyncMock(return_value=False)

    mock_engine = MagicMock()
    mock_engine.begin = MagicMock(return_value=mock_begin)

    # DÜZELTME 2: scan_iter → "async for" döngüsünde kullanılıyor.
    # Düz MagicMock veya AsyncMock __aiter__ protokolünü karşılamaz.
    # Çözüm: scan_iter'i, async_iter() generator'ını döndüren normal bir fonksiyon yap.
    mock_redis = MagicMock()
    mock_redis.delete = AsyncMock()
    mock_redis.scan_iter = MagicMock(
        return_value=async_iter(["bestsellers:electronics", "bestsellers:books"])
    )

    with patch("batch.etl.async_engine", mock_engine), \
         patch("batch.etl.get_redis_client", AsyncMock(return_value=mock_redis)), \
         patch("batch.etl.text", return_value=ANY):

        await run_etl()

    # run_sync bir kez çağrıldı mı? (Base.metadata.create_all için)
    mock_conn.run_sync.assert_called_once()

    # execute en az 2 kez çağrıldı mı? (GENERAL + CATEGORY sorguları)
    assert mock_conn.execute.await_count >= 2

    # Cache temizleme: "bestsellers:all" silindi mi?
    mock_redis.delete.assert_any_call("bestsellers:all")


# ─── TEST 2: Veritabanı hatası durumu ──────────────────────────────────────────
@pytest.mark.asyncio
async def test_run_etl_database_error():
    mock_conn = MagicMock()

    # DÜZELTME: run_sync → AsyncMock + side_effect ile hata simüle edilir.
    # Eski kodda MagicMock(side_effect=...) kullanılıyordu;
    # ama etl.py'de "await conn.run_sync(...)" var → AsyncMock zorunlu.
    mock_conn.run_sync = AsyncMock(side_effect=Exception("DB connection lost"))
    mock_conn.execute = AsyncMock()

    mock_begin = AsyncMock()
    mock_begin.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_begin.__aexit__ = AsyncMock(return_value=False)

    mock_engine = MagicMock()
    mock_engine.begin = MagicMock(return_value=mock_begin)

    # Hata durumunda redis'e hiç ulaşılmamalı — basit MagicMock yeterli
    mock_redis = MagicMock()
    mock_redis.delete = AsyncMock()

    with patch("batch.etl.async_engine", mock_engine), \
         patch("batch.etl.get_redis_client", AsyncMock(return_value=mock_redis)), \
         patch("batch.etl.log") as mock_log:

        await run_etl()

    # Hata log'u doğru mesajla çağrıldı mı?
    mock_log.error.assert_called_once_with(
        "ETL sürecinde beklenmedik hata: DB connection lost"
    )

    # Hata durumunda cache temizleme ÇALIŞMAMALI
    mock_redis.delete.assert_not_called()


# pytest tests/test_etl.py -v