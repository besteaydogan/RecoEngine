# endpoints.py
# ETL ve Kafka'dan gelen tabloları burada birleştiriyoruz
from fastapi import APIRouter, HTTPException, Query, Path
from database import get_db_connection
import psycopg2
from .models import (
    RecommendationResponse,
    ViewEvent,
    ViewRecord,
    HistoryResponse,
    DeleteResponse,
)

# rotaları (URL) gruplamak için router oluşturuyoruz
router = APIRouter()

# GET /api/recommendations/{user_id} — Kullanıcıya özel öneriler döner
@router.get("/recommendations/{user_id}", response_model = RecommendationResponse)
def get_recommendations(
     user_id: str = Path(..., min_length=1, max_length=50) 
     ):
    # veritabanına bağlan
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:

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
                    # cur.fetchall() dönerken: (('Elektronik',), ('Giyim',), ('Ev eşyası',))
                    # Ama biz sadece: ['Elektronik', 'Giyim', 'Ev eşyası'] istiyoruz

                    # row[0] = her tuple'un ilk elemanını al
                    # [... for ...] = hepsini listeye çevir


                    # eğer kullanıcı geçmişi varsa (kategori listesi boş değilse)
                    if user_categories:
                            # Not: Tabloyu VARCHAR olarak güncellediğimiz için direkt eşleşir
                            cur.execute("""
                                SELECT product_id 
                                FROM best_sellers_by_category
                                WHERE category_id = ANY(%s)
                                ORDER BY distinct_users DESC
                                LIMIT 10
                            """, (user_categories,))
                            recommendations = [row[0] for row in cur.fetchall()]

                    # NON-PERSONALIZED - geçmişi yoksa veya ürün azsa
                    # eğer öneri listesi hala 5'ten azsa, genel en çok sanatları ekle
                    # 5'ten az öneri varsa genel listeye bak, en çok satan ürünleri sırala, öneri listesine ekle(fallback)
                    if len(recommendations) < 5:
                            cur.execute("""
                                        SELECT product_id 
                                        FROM best_sellers_general 
                                        ORDER BY distinct_users DESC 
                                        LIMIT 10
                                    """)
                            existing = set(recommendations)  # zaten önerilen ürünler
                            for row in cur.fetchall():
                                if row[0] not in existing:
                                    recommendations.append(row[0])
                            
                    # Mevcut listeye ekle (aynı ürünlerin tekrarlanmaması için set kullanılabilir)
                    if not recommendations:
                        return RecommendationResponse(user_id=user_id, recommendations=[])
                    
                    return RecommendationResponse(user_id=user_id, recommendations=recommendations[:10])
            
        except psycopg2.Error as e:
            raise HTTPException(status_code=500, detail=f"Database error: {e}")

# GET /api/history/{user_id} — Kullanıcının geçmişte baktığı ürünleri döner
@router.get("/history/{user_id}", response_model = HistoryResponse)
def get_history(
    user_id: str = Path(..., min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    "SELECT COUNT(*) FROM user_views WHERE user_id = %s",
                    (user_id,)
                )
                total = cur.fetchone()[0]

                cur.execute("""
                    SELECT id, user_id, product_id, view_time
                    FROM user_views
                    WHERE user_id = %s
                    ORDER BY view_time DESC
                    LIMIT %s OFFSET %s
                """, (user_id, limit, offset))

                records = [
                    ViewRecord(id=row[0], user_id=row[1], product_id=row[2],view_time=row[3])
                    for row in cur.fetchall()
                ]

                return HistoryResponse(
                    user_id=user_id,
                    total_views=total,
                    records=records
                )
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    
# POST /api/history — Kullanıcının bir ürünü görüntülediği bilgisini kaydeder
@router.post("/history", response_model = ViewRecord, status_code=201)
def add_view(event: ViewEvent):
    try:    
        with get_db_connection() as conn:
            with conn.cursor() as cur:
            
                if event.view_date:
                    cur.execute("""
                        INSERT INTO user_views (user_id, product_id, view_time)
                        VALUES (%s, %s, %s)
                        RETURNING id, user_id, product_id, view_time
                    """, (event.user_id, event.product_id, event.view_date))
                else:
                    cur.execute("""
                        INSERT INTO user_views (user_id, product_id)
                        VALUES (%s, %s)
                        RETURNING id, user_id, product_id, view_time
                    """, (event.user_id, event.product_id))

                row = cur.fetchone()
                conn.commit()
                return ViewRecord(id=row[0], user_id=row[1], product_id=row[2], view_time=row[3])
            
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    
# DELETE /api/history/{user_id} — Kullanıcının geçmişini siler
@router.delete("/history/{user_id}", response_model = DeleteResponse)
def delete_history(
    user_id: str = Path(..., min_length=1, max_length=100)
):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("DELETE FROM user_views WHERE user_id = %s", (user_id,))

                deleted = cur.rowcount

                if deleted == 0:
                    # Eğer silinecek kayıt yoksa, yani kullanıcı geçmişi bulunamazsa 404 hatası döndür
                    conn.rollback()  # Silme işlemi yapılmadığı için rollback yapıyoruz
                    raise HTTPException(status_code=404, detail=f"User history not found for user_id: {user_id}")

                conn.commit()
                return DeleteResponse(
                    message = f"Successfully deleted history for user_id: {user_id} (deleted {deleted} records)", 
                    deleted_records=deleted,
                )
    except HTTPException:
        raise
    except psycopg2.Error as e:
        # Veritabanı hatası durumunda 500 Internal Server Error döndür
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    
# DELETE /history/{user_id}/{product_id} — Kullanıcının belirli bir ürünle ilgili geçmişini siler
@router.delete("/history/{user_id}/{product_id}", response_model = DeleteResponse)
def delete_single_view(
     user_id: str = Path(..., min_length=1, max_length=100),
    product_id: str = Path(..., min_length=1, max_length=100)
):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("DELETE FROM user_views WHERE user_id = %s AND product_id = %s", (user_id, product_id))
                
                deleted = cur.rowcount
                if deleted == 0:
                    conn.rollback()
                    raise HTTPException(status_code=404, detail=f"No view record found for user_id: {user_id} and product_id: {product_id}")
                
                conn.commit()
                return DeleteResponse(
                    message = f"Successfully deleted {deleted} view record(s) for user_id: {user_id} and product_id: {product_id}", 
                    deleted_count=deleted,
                )
        
    except HTTPException:
        raise
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    
# GET / bestsellers
@router.get("/bestsellers")
def get_bestsellers(
    category_id: str = Query(default=None, description="Kategoriye göre en çok satan ürünleri getirir. Eğer boş bırakılırsa genel en çok satanları getirir."
    )
):

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            if category_id:    
                cur.execute("""
                    SELECT product_id, distinct_users 
                    FROM best_sellers_by_category
                    WHERE category_id = %s
                    ORDER BY distinct_users DESC 
                    LIMIT 10
                """, (category_id,))
            else:
                cur.execute("""
                    SELECT product_id, distinct_users 
                    FROM best_sellers_general
                    ORDER BY distinct_users DESC 
                    LIMIT 10
                """)
            rows = cur.fetchall()
            return {
                "category_id": category_id,
                "products": [{"product_id": row[0], "distinct_users": row[1]} for row in rows
                ],
            }