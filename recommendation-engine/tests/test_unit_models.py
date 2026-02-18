# test_unit_models.py
# API modellerinin doğruluğunu test ederiz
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
        ViewEvent(product_id="prod1") # user_id eksik

# product_id zorunlu, eksikse hata vermeli
# string yerine sayı gelirse (veya min_length hatası) yakalıyor mu?
def test_view_event_invalid_types():
    with pytest.raises(ValidationError):
        # user_id min_length=1 demiştik, boş string gönderelim
        ViewEvent(user_id="", product_id="prod1")

# 2. TEST: ViewRecord Modeli (Dönen Veri Kontrolü) --------------------------------

# veritabanından dönen veri doğru şekilde modelleniyor mu?
def test_view_record_valid():
    now = datetime.now()
    # modeli doğru parametrelerle oluşturuyoruz
    record = ViewRecord(
        id=1,
        user_id="u1",
        product_id="p1",
        view_date=now  # Buraya view_time yazarsak test anında patlar!
    )
    assert record.id == 1
    assert record.view_date == now

# yanlış field adıyla model oluşturulmaya çalışılırsa hata vermeli
# az önce yaşadığımız hatayı simüle edelim
# eğer view_time gönderirsek ama model view_date bekliyorsa hata almalıyız - time ve date farkı
def test_view_record_wrong_field_name():
    with pytest.raises(ValidationError):
        # Pydantic modele olmayan bir field (view_time) ile veri atamayız
        # (eğer extra='forbid' değilse hata vermeyebilir ama view_date eksik hatası verir)
        ViewRecord(
            id=1,
            user_id="u1",
            product_id="p1",
            view_time=datetime.now() # Yanlış alan ismi
        )

# 3. TEST: DeleteResponse Modeli (Silme Yanıtı Kontrolü) --------------------------------

# silme işlemi sonrası dönen yanıtın yapısı doğru mu?
# tüm alanlar (user_id, deleted_count, message) doğru şekilde atanıyor mu?
def test_delete_response_structure():
    resp = DeleteResponse(
        user_id="deleted-user",
        deleted_count=5,
        message="Silindi"
    )
    assert resp.deleted_count == 5
    assert resp.message == "Silindi"