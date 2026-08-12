# tests/test_scheduler.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import MagicMock, patch
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from scheduler import create_scheduler

# Test: cron modunda scheduler oluşturma
def test_create_scheduler_cron():
    with patch("scheduler.AsyncIOScheduler") as MockScheduler:
        mock_instance = MagicMock()
        MockScheduler.return_value = mock_instance
        scheduler = create_scheduler(mode="cron")
        MockScheduler.assert_called_once()
        mock_instance.add_job.assert_called_once()
        _, kwargs = mock_instance.add_job.call_args
        trigger = kwargs["trigger"]
        assert isinstance(trigger, CronTrigger)
        
        assert "hour='2'" in str(trigger)
        assert "minute='0'" in str(trigger)
        assert kwargs["name"] == "ETL Job"
        
# Test: interval modunda scheduler oluşturma (varsayılan değerler)
def test_create_scheduler_interval_default():
    with patch("scheduler.AsyncIOScheduler") as MockScheduler:
        mock_instance = MagicMock()
        MockScheduler.return_value = mock_instance
        scheduler = create_scheduler(mode="interval")
        _, kwargs = mock_instance.add_job.call_args
        trigger = kwargs["trigger"]
        assert isinstance(trigger, IntervalTrigger)
        assert trigger.interval.total_seconds() == 60

# Test: interval modunda özel minutes ve seconds değerleri
def test_create_scheduler_interval_custom():
    with patch("scheduler.AsyncIOScheduler") as MockScheduler:
        mock_instance = MagicMock()
        MockScheduler.return_value = mock_instance
        scheduler = create_scheduler(mode="interval", minutes=0, seconds=10)
        _, kwargs = mock_instance.add_job.call_args
        trigger = kwargs["trigger"]
        assert isinstance(trigger, IntervalTrigger)
        assert trigger.interval.total_seconds() == 10

# Test: main fonksiyonu scheduler'ı başlatıp çalışır durumda tutuyor mu?
# Bu test biraz daha karmaşık, çünkü main() sonsuz döngü içeriyor.
# Onu kısa devre yapmak için asyncio.sleep'i mock'layacağız.
@pytest.mark.asyncio
async def test_main_lifecycle():
    with patch("scheduler.create_scheduler") as mock_create, \
         patch("scheduler.asyncio.sleep", new_callable=MagicMock) as mock_sleep, \
         patch("scheduler.get_logger") as mock_logger:
        
        mock_scheduler = MagicMock()
        mock_create.return_value = mock_scheduler
        
        # KeyboardInterrupt simülasyonu: sleep'i çağırınca hata fırlat
        mock_sleep.side_effect = KeyboardInterrupt
        
        # main()'i asenkron çalıştır
        from scheduler import main
        await main()  # KeyboardInterrupt yakalanınca dönecek
        
        # Scheduler start edildi mi?
        mock_scheduler.start.assert_called_once()
        # Scheduler shutdown edildi mi?
        mock_scheduler.shutdown.assert_called_once()

# pytest tests/test_scheduler.py -v