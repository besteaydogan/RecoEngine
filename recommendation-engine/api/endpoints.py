# endpoints.py
# ETL ve Kafka'dan gelen tabloları burada birleştiriyoruz
from fastapi import APIRouter, HTTPException
from database import get_db_connection
from .models import RecommendationResponse

# rotaları (URL) gruplamak için router oluşturuyoruz
router = APIRouter()

@router.get("/recommendations/{user_id}", response_model = RecommendationResponse)
def get_recommendations(user_id: str):
    # veritabanına bağlan
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code = 500, detail = "Veritabanına bağlanılamadı")
    
    cur = conn.cursor()

    # PERSONALIZED - user_views tablosuna bak
    # kafka'nın doldurduğu tablodan kullanıcının en çok baktığı 3 kategori alınır
    cur.execute("""
    SELECT p.category_id
    FROM user_views uv
    JOIN products p ON uv.product_id = p.product_id
    WHERE uv.user_id = %s
    GROUP BY p.category_id
    ORDER BY COUNT(*) DESC
    LIMIT 3
    """, (user_id,))

    # gelen kategorileri bir listeye aktar
    user_categories = [row[0] for row in cur.fetchall()]
    recommendations = []

    # eğer kullanıcı geçmişi varsa (kategori listesi boş değilse)
    if user_categories:
        # ETL'in hazırladığı 'best_sellers_by_category' tablosundan ürünleri çeker
        cur.execute("""
        SELECT product_id FROM best_sellers_by_category
        WHERE category_id = ANY(%s)
        ORDER BY distinct_users DESC
        LIMIT 10
        """, (user_categories,))
        recommendations = [row[0] for row in cur.fetchall()]

    # NON-PERSONALIZED - geçmişi yoksa veya ürün azsa
    # eğer öneri listesi hala 5'ten azsa, genel en çok sanatları ekle
    if len(recommendations) < 5:
        cur.execute("SELECT product_id FFROM best_sellers_general LIMIT 10")
        recommendations = [row[0] for row in cur.fetchall()]

    # temizlik: cursor ve bağlantıyı kapat
    cur.close()
    conn.close()

    # kural gereği 5 üründen az varsa boş dön, yoksa ilk 10'u ver
    if len(recommendations) < 5:
        return{"user_id": user_id, "recommendations": []}
    
    return {"user_id": user_id, "recommendations": recommendations[:10]}