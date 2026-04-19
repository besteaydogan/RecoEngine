# endpoints.py
# Tüm HTTP endpoint'leri burada tanımlanır.
# İş mantığı crud.py'de; HTTP yönetimi (path, status code, hata) burada.

# FastAPI'nin temel araçları: router, HTTPException, Query, Path, Dependency Injection (Depends)
from fastapi import APIRouter, HTTPException, Query, Path, Depends
# Asenkron veritabanı oturumu tipi (SQLAlchemy)
from sqlalchemy.ext.asyncio import AsyncSession

# Veritabanı oturumu bağımlılığını sağlayan fonksiyon (get_async_session)
from database import get_async_session
# Tüm veritabanı işlemlerini içeren CRUD fonksiyonları
from api import crud
# Pydantic modelleri (request/response doğrulama ve serileştirme)
from api.models import (
    RecommendationItem,
    RecommendationResponse,
    ViewEvent,
    ViewRecord,
    HistoryResponse,
    DeleteResponse,
    ProductResponse,
    BestSellerItem,
    BestSellersResponse,
)
# Redis önbellek yardımcıları (get_cache, set_cache)
from cache import get_cache, set_cache

# Tüm endpoint'ler bu router'a eklenir, sonra main.py'de FastAPI'ye tanıtılır
router = APIRouter()


# -------------------- ÜRÜNLER --------------------

# GET /api/products - Tüm ürünleri sayfalayarak listele
@router.get("/products", response_model=list[ProductResponse])
async def list_products(
    # Sayfalama parametreleri: limit (1-100 arası, varsayılan 20), offset (0 ve üstü)
    limit: int = Query(default=20, ge=1, le=100, description="Dönecek maksimum ürün sayısı"),
    offset: int = Query(default=0, ge=0, description="Atlanacak ürün sayısı"),
    # Dependency Injection ile otomatik olarak yeni bir async session alınır
    db: AsyncSession = Depends(get_async_session)
):
    # crud fonksiyonu limit/offset ile veritabanından ürünleri çeker
    products = await crud.get_all_products(db, limit=limit, offset=offset)
    # Her bir Product ORM nesnesini ProductResponse modeline dönüştür
    return [
        ProductResponse(product_id=p.product_id, category_id=p.category_id)
        for p in products
    ]

# GET /api/products/{product_id} - Tek bir ürünü ID ile getir
@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    # Path parametresi: min_length ve max_length ile doğrulama
    product_id: str = Path(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_async_session),
):
    product = await crud.get_product_by_id(db, product_id)
    # Eğer ürün yoksa HTTP 404 hatası fırlat
    if not product:
        raise HTTPException(status_code=404, detail=f"Ürün bulunamadı: {product_id}")
    return ProductResponse(
        product_id=product.product_id,
        category_id=product.category_id,
    )


# -------------------- ÖNERİ SİSTEMİ (kişiselleştirilmiş) --------------------

# GET /api/recommendations/{user_id} - Kullanıcıya özel ürün önerileri döner
@router.get("/recommendations/{user_id}", response_model=RecommendationResponse)
async def get_recommendations(
    user_id: str = Path(..., min_length=1, max_length=50),
    db: AsyncSession = Depends(get_async_session),
):
    # Adım 1: Kullanıcının en çok görüntülediği 3 kategoriyi bul
    user_categories = await crud.get_user_top_categories(db, user_id, limit=3)
    
    recommendations_list = []
    existing_ids = set()

    # Adım 2: Kişiselleştirilmiş önerileri topla (en fazla 10)
    if user_categories:
        category_recs = await crud.get_recommendations_by_categories(
            db, user_categories, limit=10
        )
        for product_id, category_id in category_recs:
            if product_id not in existing_ids:
                recommendations_list.append({
                    "product_id": product_id,
                    "category_id": category_id,
                    "personalized": True
                })
                existing_ids.add(product_id)

    # Adım 3: Eksikleri genel en çok satanlarla tamamla (sadece < 5 ise tetiklenir)
    if len(recommendations_list) < 5:
        general_recs = await crud.get_general_bestsellers(db, limit=10)
        for product_id, category_id in general_recs:
            if product_id not in existing_ids:
                recommendations_list.append({
                    "product_id": product_id,
                    "category_id": category_id,
                    "personalized": False
                })
                existing_ids.add(product_id)
            # Hem kişisel hem genel toplamda 10 ürünü geçme
            if len(recommendations_list) >= 10:
                break

    # Adım 4: Gereksinim kontrolü — minimum 5 ürün yoksa boş liste dön
    if len(recommendations_list) < 5:
        return RecommendationResponse(
            user_id=user_id,
            recommendations=[],
            type="empty"  # ya da gereksinime göre "non-personalized" bile denebilir
        )

    # Adım 5: Yanıt tipini belirle (listenin çoğunluğu kişisel mi?)
    # Eğer en az bir kişiselleştirilmiş öğe varsa "personalized", yoksa "non-personalized"
    response_type = "personalized" if any(item["personalized"] for item in recommendations_list) else "non-personalized"

    return RecommendationResponse(
        user_id=user_id,
        recommendations=recommendations_list[:10],
        type=response_type
    )

# -------------------- KULLANICI GEÇMİŞİ --------------------

# GET /api/history/{user_id} - Kullanıcının görüntüleme geçmişini sayfalı olarak getir
@router.get("/history/{user_id}", response_model=HistoryResponse)
async def get_history(
    user_id: str = Path(..., min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_async_session),
):
    total, records = await crud.get_user_history(db, user_id, limit, offset)
    return HistoryResponse(
        user_id=user_id,
        total=total,
        records=[
            ViewRecord(
                id=r["id"],
                user_id=r["user_id"],
                product_id=r["product_id"],
                category_id=r["category_id"],
                view_date=r["view_date"],
            )
            for r in records
        ],
    )

# POST /api/history - Kullanıcının bir ürünü görüntülediğini kaydet (201 Created)
@router.post("/history", response_model=ViewRecord, status_code=201)
async def add_view(
    event: ViewEvent,
    db: AsyncSession = Depends(get_async_session),
):
    # Görüntüleme kaydını ekle
    new_view = await crud.add_view_event(
        db,
        user_id=event.user_id,
        product_id=event.product_id,
        view_date=event.view_date,
    )
    
    # Ürün bilgisini al (kategori ID'si için)
    product = await crud.get_product_by_id(db, event.product_id)
    category_id = product.category_id if product else None
    
    return ViewRecord(
        id=new_view.id,
        user_id=new_view.user_id,
        product_id=new_view.product_id,
        view_date=new_view.view_date,
        category_id=category_id,   # Artık doğru değer
    )

# DELETE /api/history/{user_id} - Kullanıcının tüm geçmişini sil
@router.delete("/history/{user_id}", response_model=DeleteResponse)
async def delete_history(
    user_id: str = Path(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_async_session),
):
    deleted_count = await crud.delete_user_history(db, user_id)
    if deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Kullanıcı geçmişi bulunamadı: {user_id}",
        )
    return DeleteResponse(
        user_id=user_id,
        deleted_count=deleted_count,
        message=f"{user_id} için {deleted_count} kayıt silindi.",
    )

# DELETE /api/history/{user_id}/{product_id} - Belirli bir ürüne ait geçmiş kaydını sil
@router.delete("/history/{user_id}/{product_id}", response_model=DeleteResponse)
async def delete_single_view(
    user_id: str = Path(..., min_length=1, max_length=100),
    product_id: str = Path(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_async_session),
):
    deleted_count = await crud.delete_single_view(db, user_id, product_id)
    if deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Kayıt bulunamadı — user_id: {user_id}, product_id: {product_id}",
        )
    return DeleteResponse(
        user_id=user_id,
        deleted_count=deleted_count,
        message=f"{user_id} için {product_id} ürününe ait {deleted_count} kayıt silindi.",
    )


# -------------------- EN ÇOK SATANLAR (önbellekli) --------------------

# GET /api/bestsellers?category_id=... - Kategori bazlı veya genel en çok satanlar
@router.get("/bestsellers", response_model=BestSellersResponse)
async def get_bestsellers(
    # Query parametresi, opsiyonel (None olabilir)
    category_id: str = Query(
        default=None,
        description="Dolu: o kategorinin en çok satanları. Boş: genel liste.",
    ),
    db: AsyncSession = Depends(get_async_session),
):
    # Önbellek anahtarı: "bestsellers:all" veya "bestsellers:electronics" gibi
    cache_key = f"bestsellers:{category_id}" if category_id else "bestsellers:all"

    # Önce Redis'ten kontrol et
    cached_data = await get_cache(cache_key)
    if cached_data:
        # Önbellekte varsa direkt dön (Pydantic modeline unpack ederek)
        return BestSellersResponse(**cached_data)

    # Önbellek yoksa veritabanına sor
    rows = await crud.get_bestsellers(db, category_id=category_id)
    # Veriyi response modelinin beklediği formata dönüştür
    response_data = {
        "category_id": category_id,
        "products": [{"product_id": row[0], "distinct_users": row[1]} for row in rows]
    }

    # 1 saat boyunca önbelleğe al
    await set_cache(cache_key, response_data, expire=3600)

    return BestSellersResponse(**response_data)