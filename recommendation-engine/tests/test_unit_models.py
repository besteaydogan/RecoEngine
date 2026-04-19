# test_unit_models.py
# API modellerinin (Pydantic şemalarının) doğruluğunu test ederiz.
#
# DÜZELTME: test_api.py ve test_etl.py gibi, bu dosyaya da sys.path düzeltmesi eklendi.
# Sebep: pytest tests/ klasöründen çalışırken Python, projenin kök dizinini
# otomatik olarak sys.path'e eklemez. Olmayınca "from api.models import ..."
# → ModuleNotFoundError: No module named 'api' hatası alınır.
# sys.path.insert(0, parent.parent) → tests/ klasörünün iki üstü = proje kökü
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import datetime
from pydantic import ValidationError
from api.models import ViewEvent, ViewRecord, DeleteResponse

# 1. TEST: ViewEvent Modeli (Gelen Veri Kontrolü) --------------------------------

# geçerli veri ile model oluşturulabiliyor mu?
def test_view_event_valid():
    event = ViewEvent(user_id="user123", product_id="prod999")
    assert event.user_id == "user123"
    assert event.product_id == "prod999"
    assert event.view_date is None

# user_id zorunlu, eksikse hata vermeli
def test_view_event_invalid_missing_fields():
    # pytest.raises ile ValidationError vermesini beklediğimizi söylüyoruz
    with pytest.raises(ValidationError):
        ViewEvent(product_id="prod1")  # user_id eksik

# product_id zorunlu, boş string min_length=1 kuralını ihlal eder
def test_view_event_invalid_types():
    with pytest.raises(ValidationError):
        # user_id min_length=1 demiştik, boş string gönderelim
        ViewEvent(user_id="", product_id="prod1")

# 2. TEST: ViewRecord Modeli (Dönen Veri Kontrolü) --------------------------------

# veritabanından dönen veri doğru şekilde modelleniyor mu?
def test_view_record_valid():
    now = datetime.now()
    record = ViewRecord(
        id=1,
        user_id="u1",
        product_id="p1",
        view_date=now   # Doğru field adı: view_date (view_time değil!)
    )
    assert record.id == 1
    assert record.view_date == now

# yanlış field adıyla model oluşturulmaya çalışılırsa hata vermeli
# view_time gönderiyoruz ama model view_date bekliyor → view_date eksik → ValidationError
def test_view_record_wrong_field_name():
    with pytest.raises(ValidationError):
        ViewRecord(
            id=1,
            user_id="u1",
            product_id="p1",
            view_time=datetime.now()  # Yanlış alan ismi — model bunu tanımaz
        )

# 3. TEST: DeleteResponse Modeli (Silme Yanıtı Kontrolü) --------------------------------

# silme işlemi sonrası dönen yanıtın yapısı doğru mu?
def test_delete_response_structure():
    resp = DeleteResponse(
        user_id="deleted-user",
        deleted_count=5,
        message="Silindi"
    )
    assert resp.deleted_count == 5
    assert resp.message == "Silindi"