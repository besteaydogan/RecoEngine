# models.py
# dış dünyaya hangi formatta cevap vereceğimizi burada belirliyoruz
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# API'den dönecek olan tavsiye listesinin şablonu
class RecommendationResponse(BaseModel):
    user_id: str # hangi kullanıcı için olduğu
    recommendations: List[str] # önerilen ürün id'lerinin listesi ["prod1", "prod2"]

# POST/history endpoint'ine gelen verinin şablonu
class ViewEvent(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=100, description="Kullanıcı ID") # zorunlu, boş olamaz
    product_id: str = Field(..., min_length=1, max_length=100, description="Ürün ID") # zorunlu, boş olamaz
    view_date: Optional[datetime] = Field(default=None, description="Görüntüleme tarihi. Verilmezse sunucu zamanı kullanılır") # opsiyonel, eğer yoksa veritabanında CURRENT_TIMESTAMP atanır
# Field(...) → bu alan zorunlu
# min_length=1 → boş string geçemez
# Optional[datetime] → bu alan olmak zorunda değil

# GET/history/{user_id} endpoint'inden dönecek verinin şablonu
class ViewRecord(BaseModel):
    id: int
    user_id: str
    product_id: str
    view_date: datetime

# GET/history/{user_id} endpoint'inden dönecek verinin şablonu
class HistoryResponse(BaseModel):
    user_id: str
    total: int  # toplam kayıt sayısı pagination için önemli
    records: List[ViewRecord]

# DELETE/clear-history endpoint'ine gelecek verinin şablonu
class DeleteResponse(BaseModel):
    user_id: str
    deleted_count: int
    message: str
