# endpoints.py
# Tüm HTTP endpoint'leri burada tanımlanır.
# İş mantığı crud.py'de; HTTP yönetimi (path, status code, hata) burada.
#
# GEÇİŞ TAMAMLANDI:
#   Tüm endpoint'ler artık async SQLAlchemy + crud.py kullanıyor.
#   psycopg2 ve ham SQL bu dosyadan tamamen kaldırıldı.

from fastapi import APIRouter, HTTPException, Query, Path, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session # bu endpoint çağırıldığında otomatik olarak db bağlantısını açar
from api import crud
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
from cache import get_cache, set_cache
# tüm endpoint'ler bu router'a eklenir, sonra main.py'de FastAPI'ye tanıtılır
router = APIRouter()


# ÜRÜNLER
# tüm ürünleri listeleyen yapı
@router.get("/products", response_model=list[ProductResponse])
async def list_products(
    # OOM (Out of Memory) riskini önlemek için sayfalandırma (pagination) eklendi.
    limit: int = Query(default=20, ge=1, le=100, description="Dönecek maksimum ürün sayısı"),
    offset: int = Query(default=0, ge=0, description="Atlanacak ürün sayısı"),
    db: AsyncSession = Depends(get_async_session)
):
    # crud.py artık limit ve offset parametrelerini alıyor
    products = await crud.get_all_products(db, limit=limit, offset=offset)
    return [
        ProductResponse(product_id=p.product_id, category_id=p.category_id)
        for p in products
    ]

@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    # url'den gelen product_i'yi alır ve uzunluğunu doğrular, sonra veritabanından çekip döner
    product_id: str = Path(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_async_session),
):
    product = await crud.get_product_by_id(db, product_id)
    # ürün veritabanında yoksa istemciye 404 Not Found hatası döner, varsa detaylarıyla birlikte cevaba eklenir
    if not product:
        raise HTTPException(status_code=404, detail=f"Ürün bulunamadı: {product_id}")
    # ürün bulunduysa response modeline çevirip döndürürüz 
    return ProductResponse(
        product_id=product.product_id,
        category_id=product.category_id,
    )

# ÖNERİ SİSTEMİ - service layer mantığı
# kullanıcıya özel öneriler döner. Mantık:
#   1. Kullanıcının en çok baktığı 3 kategoriyi bul (user_views + products JOIN)
#   2. Bu kategorilerdeki en çok satılan ürünleri al (best_sellers_by_category)
#   3. 5'ten az öneri varsa genel en çok satanlarla tamamla (fallback)
@router.get("/recommendations/{user_id}", response_model=RecommendationResponse)
async def get_recommendations(
    user_id: str = Path(..., min_length=1, max_length=50),
    db: AsyncSession = Depends(get_async_session),
):
    # Adım 1 — kişiselleştirilmiş kategoriler
    user_categories = await crud.get_user_top_categories(db, user_id, limit=3)
    recommendations_list = []
    existing_ids = set()  # tekrar eden ürün eklememek için kontrol seti

    if user_categories:
        # Adım 2 — kategoriye özel öneriler
        category_recs = await crud.get_recommendations_by_categories(db, user_categories, limit=10)
        for product_id, category_id in category_recs:
            if product_id not in existing_ids:
                recommendations_list.append({"product_id": product_id, "category_id": category_id, "personalized": True})
                existing_ids.add(product_id)

    if len(recommendations_list) < 5:
        # Adım 3 — fallback: genel en çok satanlar
        general_recs = await crud.get_general_bestsellers(db, limit=10)
        for product_id, category_id in general_recs:
            if product_id not in existing_ids:
                recommendations_list.append({"product_id": product_id, "category_id": category_id, "personalized": False})
                existing_ids.add(product_id)
            if len(recommendations_list) >= 10:
                break

    return RecommendationResponse(
        user_id=user_id,
        recommendations=recommendations_list[:10],
    )


# KULLANICI GEÇMİŞİ
# kullanıcının görüntüleme geçmişini yönetmek için endpoint'ler: ekleme, listeleme, silme
@router.get("/history/{user_id}", response_model=HistoryResponse)
async def get_history(
    user_id: str = Path(..., min_length=1, max_length=100),
    # sayfalama (pagination): limit ve offset, sırasıyla dönecek kayıt sayısı ve başlangıç noktası
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_async_session),
):
    # veritabanından hem toplam sayıyı hem de istenen sayfadaki kayıtları alır
    total, records = await crud.get_user_history(db, user_id, limit, offset)
    # sonucu response modeline uygun şekilde inşaa et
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

# kullanıcının bir ürünü görüntülediğini kaydeder 
# view_date verilmezse veritabanı sunucu zamanını kullanır
@router.post("/history", response_model=ViewRecord, status_code=201)
async def add_view(
    event: ViewEvent,
    db: AsyncSession = Depends(get_async_session),
):
    # yeni bir görüntüleme kaydı ekler
    # veritabanına ekledikten sonra oluşturulan kaydın detaylarını döner
    # crud katmanına veriyi gönderip tabloya yazdır
    new_view = await crud.add_view_event(
        db,
        user_id=event.user_id,
        product_id=event.product_id,
        view_date=event.view_date,
    )
    return ViewRecord(
        id=new_view.id,
        user_id=new_view.user_id,
        product_id=new_view.product_id,
        view_date=new_view.view_date,
    )

# kullanıcının tüm görüntüleme geçmişini siler veya belirli bir ürüne ait kayıtları siler
# silme işlemi başarılıysa kaç kaydın silindiği bilgisini döner, kullanıcı veya kayıt bulunamazsa 404 hatası verir
@router.delete("/history/{user_id}", response_model=DeleteResponse)
async def delete_history(
    user_id: str = Path(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_async_session),
):
    # kullanıcının tüm görüntüleme geçmişini siler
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

# kullanıcının belirli bir ürüne ait görüntüleme kayıtlarını siler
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


# EN ÇOK SATANLAR
# kategoriye özel veya genel en çok satan ürünleri döner.
@router.get("/bestsellers", response_model=BestSellersResponse)
async def get_bestsellers(
    # category_id opsiyonel - query parameter - girilmezse none olur
    category_id: str = Query(
        default=None,
        description="Dolu: o kategorinin en çok satanları. Boş: genel liste.",
    ),
    db: AsyncSession = Depends(get_async_session),
):
    # cahce anahtarı belirleme
    cache_key = f"bestsellers:{category_id}" if category_id else "bestsellers:all"

    # cache'den veri al
    cached_data = await get_cache(cache_key)
    if cached_data:
        # veri cache'te varsa anında dön
        # pydantic modeline açarak(unpacking **)
        return BestSellersResponse(**cached_data)
    # data = {"a": 1, "b": 2} ise;
    # Model(**data) demek, aslında Model(a=1, b=2) demektir.

    # cache'te yoksa veri tabanına git
    # category_id verilirse o kategoriye özel en çok satanları, verilmezse genel en çok satanları döner
    rows = await crud.get_bestsellers(db, category_id=category_id)
    # ham veri -> json(sözlük) formatına çevir
    response_data = {
        "category_id": category_id,
        "products": [{"product_id": row[0], "distinct_users": row[1]} for row in rows]
    }

    # sonucu redise yaz
    await set_cache(cache_key, response_data, expire=3600)  # 1 saat geçerlilik

    return BestSellersResponse(**response_data)