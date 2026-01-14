# models.py
# dış dünyaya hangi formatta cevap vereceğimizi burada belirliyoruz
from pydantic import BaseModel
from typing import List

# API'den dönecek olan tavsiye listesinin şablonu
class RecommendationResponse(BaseModel):
    user_id: str # hangi kullanıcı için olduğu
    recommendations: List[str] # önerilen ürün id'lerinin listesi ["prod1", "prod2"]
