# models.py
# Dış dünyaya hangi formatta cevap vereceğimizi burada belirliyoruz.
# Bu dosya tamamen HTTP katmanına aittir — veritabanıyla ilgisi yok.

from unittest.mock import Base

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

from sqlalchemy import Column, String, Integer, DateTime, PrimaryKeyConstraint
from sqlalchemy.sql import func
from database import Base

class BestSellersGeneral(Base):
    __tablename__ = "best_sellers_general"
    
    product_id = Column(String(50), primary_key=True)
    distinct_users = Column(Integer)
    calculated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class BestSellersByCategory(Base):
    __tablename__ = "best_sellers_by_category"
    
    category_id = Column(String(50))
    product_id = Column(String(50))
    distinct_users = Column(Integer)
    calculated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Bileşik (Composite) Primary Key tanımı
    __table_args__ = (
        PrimaryKeyConstraint('category_id', 'product_id'),
    )

# ── Öneriler ─────────────────────────────────────────────────────────────────

class RecommendationItem(BaseModel):
    product_id: str
    category_id: Optional[str] = None
    personalized: bool = False  # Bu ürün kullanıcının geçmişine göre mi önerildi?

class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: List[RecommendationItem]   # ["prod_1", "prod_2", ...]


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