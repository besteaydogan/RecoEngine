# models.py
# Dış dünyaya hangi formatta cevap vereceğimizi burada belirliyoruz.
# Bu dosya tamamen HTTP katmanına aittir — veritabanıyla ilgisi yok.

# istemciye hangi alanları içeren bir JSON döneceğini (HistoryResponse, ProductResponse gibi modellerle response şeması) tanımlayarak,
# CRUD katmanından gelen ham veri ile HTTP katmanı arasında bir veri doğrulama ve biçimlendirme köprüsü görevi görür.

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# ── Öneriler ─────────────────────────────────────────────────────────────────

class RecommendationItem(BaseModel):
    product_id: str
    category_id: Optional[str] = None
    personalized: bool = False  # Bu ürün kullanıcının geçmişine göre mi önerildi?

class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: List[RecommendationItem]   # ["prod_1", "prod_2", ...]
    type: str 


# ── Görüntüleme geçmişi ───────────────────────────────────────────────────────

class ViewEvent(BaseModel):
    """POST /history — gelen istek gövdesi"""
    user_id: str    = Field(..., min_length=1, max_length=100) # boş veri gönderilmesi engellenir
    product_id: str = Field(..., min_length=1, max_length=100)
    view_date: Optional[datetime] = Field(
        default=None,
        description="Verilmezse sunucu zamanı atanır (DB default)"
    )


class ViewRecord(BaseModel):
    """Tek bir görüntüleme kaydı — GET /history ve POST /history cevabı"""
    id: int
    user_id: str
    product_id: str
    category_id: Optional[str] = None
    view_date: datetime


class HistoryResponse(BaseModel):
    """GET /history/{user_id} cevabı — sayfalandırma bilgisiyle birlikte"""
    user_id: str
    total: int          # toplam kayıt sayısı (pagination için)
    records: List[ViewRecord]


# ── Silme işlemi ──────────────────────────────────────────────────────────────

class DeleteResponse(BaseModel):
    user_id: str
    deleted_count: int
    message: str


# ── Ürünler ───────────────────────────────────────────────────────────────────

class ProductResponse(BaseModel):
    """GET /products ve GET /products/{product_id} cevabı"""
    product_id: str
    category_id: Optional[str] = None


# ── En çok satanlar ───────────────────────────────────────────────────────────

class BestSellerItem(BaseModel):
    product_id: str
    distinct_users: int


class BestSellersResponse(BaseModel):
    category_id: Optional[str] = None
    products: List[BestSellerItem]