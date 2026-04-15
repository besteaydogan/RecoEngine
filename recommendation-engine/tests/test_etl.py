# tests/test_etl.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, ANY
from batch.etl import run_etl

@pytest.mark.asyncio
async def test_run_etl_success():
    mock_conn = MagicMock()
    mock_conn.run_sync = MagicMock()
    mock_conn.execute = AsyncMock()

    mock_begin = AsyncMock()
    mock_begin.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_begin.__aexit__ = AsyncMock()

    mock_engine = MagicMock()
    mock_engine.begin = MagicMock(return_value=mock_begin)

    mock_redis = AsyncMock()
    mock_redis.scan_iter = MagicMock()
    mock_redis.scan_iter.return_value.__aiter__ = MagicMock(return_value=iter(["bestsellers:electronics", "bestsellers:books"]))

    with patch("batch.etl.async_engine", mock_engine), \
         patch("batch.etl.get_redis_client", AsyncMock(return_value=mock_redis)), \
         patch("batch.etl.text", return_value=ANY):   # ← text mock'u eklendi

        await run_etl()

    mock_conn.run_sync.assert_called_once()
    assert mock_conn.execute.await_count >= 2
    mock_redis.delete.assert_any_call("bestsellers:all")
    # ... pattern silme kontrolü ...

@pytest.mark.asyncio
async def test_run_etl_database_error():
    mock_conn = MagicMock()
    mock_conn.run_sync = MagicMock(side_effect=Exception("DB connection lost"))
    mock_conn.execute = AsyncMock()

    mock_begin = AsyncMock()
    mock_begin.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_begin.__aexit__ = AsyncMock()

    mock_engine = MagicMock()
    mock_engine.begin = MagicMock(return_value=mock_begin)

    mock_redis = AsyncMock()

    with patch("batch.etl.async_engine", mock_engine), \
         patch("batch.etl.get_redis_client", AsyncMock(return_value=mock_redis)), \
         patch("batch.etl.log") as mock_log:

        await run_etl()

    mock_log.error.assert_called_once_with("ETL sürecinde beklenmedik hata: DB connection lost")
    mock_redis.delete.assert_not_called()   # ← hala bu kontrole ihtiyaç yok, ancak kalabilir

# pytest tests/test_etl.py -v