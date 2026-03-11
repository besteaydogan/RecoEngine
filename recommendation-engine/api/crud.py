# crud.py
# Tüm veritabanı okuma/yazma işlemleri burada toplanır.
# Endpoint'ler HTTP yönetir; crud.py veritabanını yönetir.
#
# Her fonksiyon:
#   - db: AsyncSession alır (FastAPI Depends() tarafından enjekte edilir)
#   - SQLAlchemy ORM nesnesi veya None döner
#   - HTTP hataları (HTTPException) VERMEZ — bu endpoint'in sorumluluğu

from datetime import datetime
from typing import Optional

from sqlalchemy import select, delete, func # SQL yazmak yerine Python objeleriyle sorgu yazmamıza olanak tanır
from sqlalchemy.exc import IntegrityError # unique veya foreign key kısıtlamaları ihlal edildiğinde fırlatılan hatadır
from sqlalchemy.ext.asyncio import AsyncSession # async veritabanı oturumu - tüm crud işlemleri bu oturum üzerinden yürütülür

# veritabanı tablolarını temsil eden ORM modelleri
from api.orm_models import (
    Product,
    UserView,
    BestSellerByCategory,
    BestSellerGeneral,
)

# istenen ürün bulunamadığında hata döner 
class ProductNotFoundError(Exception):
    pass

# ÜRÜNLER
# tüm ürünleri liste olarak döndürür
async def get_all_products(db: AsyncSession, limit: int = 20, offset: int = 0) -> list[Product]:
    # SELECT * FROM products
    result = await db.execute(select(Product).limit(limit).offset(offset))
    return result.scalars().all() # product nesnelerinden oluşan bir listeye çevrilir


# id üzerinden tek bir ürün bulma - bulunmazsa None döner
async def get_product_by_id(db: AsyncSession, product_id: str) -> Product | None:
    # SELECT * FROM products WHERE product_id = :product_id
    result = await db.execute(
        select(Product).where(Product.product_id == product_id)
    )
    # sadece 1 kayıt bekler, yoksa çökmez None döner - aynı id ile birden fazla kayıt varsa hata verir
    return result.scalar_one_or_none()

# kullanıcının görüntüleme geçmişini sayfalandırarak döndürür - user_views
async def get_user_history(
    db: AsyncSession,
    user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[dict]]: # Dönüş tipini dict yaptık (kolay kullanım için)
    # toplam kaç kayıt var? - sayfalandırma için şart
    # SELECT COUNT(*) FROM user_views WHERE user_id = :user_id
    count_result = await db.execute(
        select(func.count()).where(UserView.user_id == user_id)
    )
    total = count_result.scalar_one()

    # JOIN işlemi: UserView ve Product birleştiriliyor
    # order_by(desc) -> en son bakılan ürün en üstte görünsün
    records_result = await db.execute(
        select(UserView, Product.category_id)
        .outerjoin(Product, UserView.product_id == Product.product_id) # bir ürün silindiğinde ürün bilgisi olmasa bile kullanıcının oraya tıkladığı bilgisi(geçmiş) kaybolmaz
        .where(UserView.user_id == user_id)
        .order_by(UserView.view_date.desc())
        .limit(limit)
        .offset(offset)
    )
    
    # gelen ham veriyi dict listesine çeviriyoruz
    # uv -> user_views tablosunda tüm sütunları içeren ORM objesi
    # cat_id -> Product tablosundan JOIN ile gelen tek bir değer
    # record_result -> [(<UserView Objesi>, 5), (<UserView Objesi>, 12), ...]
    records = []
    for uv, cat_id in records_result:
        records.append({
            "id": uv.id,
            "user_id": uv.user_id,
            "product_id": uv.product_id,
            "view_date": uv.view_date,
            "category_id": cat_id
        })

    return total, records

# kullanıcının bir ürünü görüntülediğini kaydeder — INSERT INTO user_views ...
# user_views tablosuna yeni bir kayıt ekler. 
# view_date verilmezse DB server_default (CURRENT_TIMESTAMP) kullanır.
async def add_view_event(
    db: AsyncSession,
    user_id: str,
    product_id: str,
    view_date: Optional[datetime] = None,
) -> UserView:
    # view_date varsa ekler, yoksa boş bırakıp DB varsayılanına bırakır
    new_view = UserView(
        user_id=user_id,
        product_id=product_id,
        **({"view_date": view_date} if view_date else {}),
    )
    # nesneyi session'a ekler
    db.add(new_view) # nesne session'a eklenir
    
    try:
        await db.commit() # veritabanına yazmadan önce yeni kaydı işler - ID ve timestamp gibi otomatik alanlar doldurulur
        await db.refresh(new_view) # yeni kaydın ID'si ve timestamp gibi otomatik alanları doldurulur
    except IntegrityError:
        await db.rollback() # hata durumunda işlemi geri alır
        raise ProductNotFoundError(f"Ürün '{product_id}' bulunamadı.")
    return new_view # id'si olan tam bir nesne döner

# Kullanıcının tüm görüntüleme geçmişini siler 
# DELETE FROM user_views WHERE user_id = :user_id
async def delete_user_history(db: AsyncSession, user_id: str) -> int:
    result = await db.execute(
        delete(UserView).where(UserView.user_id == user_id)
    )
    await db.commit()
    return result.rowcount # silinen kayıt satır sayısını döndürür

# kullanıcının belirli bir ürüne ait görüntüleme kayıtlarını siler 
# DELETE FROM user_views WHERE user_id = :user_id AND product_id = :product_id
# execute -> işaretleme , commit -> kalıcı diske yazar
async def delete_single_view(
    db: AsyncSession, user_id: str, product_id: str
) -> int:
    result = await db.execute(
        delete(UserView).where(
            UserView.user_id == user_id,
            UserView.product_id == product_id,
        )
    )
    await db.commit()
    return result.rowcount # silinen kayıt satır sayısı döner

# rowcount önemi
# işlem tamam! deyip geçmesin kayıt yoksa yani silinen satır yoksa uyarısını versin

# ÖNERİ SİSTEMİ
# kullanıcının en çok görüntülediği ürünlerin kategorilerini döner
async def get_user_top_categories(
    db: AsyncSession, user_id: str, limit: int = 3
) -> list[str]:
    result = await db.execute(
        select(Product.category_id)
        .join(UserView, UserView.product_id == Product.product_id) # kullanıcının görüntülediği ürünler ile ürün tablosunu birleştirir - user_views ve product tablosu
        .where(UserView.user_id == user_id) # sadece belirli bir kullanıcıya ait görüntüleme kayıtlarını filtreler
        .group_by(Product.category_id) # her kategori için gruplama yapar
        .order_by(func.count().desc()) # hangi kategori en çok izlenmişse onu en üste alır.
        .limit(limit) # limit yukarıda 3
    )
    # fetchall() ile gelen tuple listesini tekil string listesine dönüştürür (List Comprehension).
    return [row[0] for row in result.fetchall()]
    # her demetin ilk elemanını alarak düz bir string listesi döner. Örneğin: [('electronics',), ('books',), ('clothing',)] → ['electronics', 'books', 'clothing']

# kategoriye özel en çok satılan ürünleri döner — 
# SELECT product_id FROM best_sellers_by_category 
async def get_recommendations_by_categories(
    db: AsyncSession, category_ids: list[str], limit: int = 10
) -> list[tuple[str, str]]:
    result = await db.execute(
        select(BestSellerByCategory.product_id, BestSellerByCategory.category_id)
        .where(BestSellerByCategory.category_id.in_(category_ids))
        .order_by(BestSellerByCategory.distinct_users.desc())
        .limit(limit)
    )
    return result.fetchall() 

# kategori bağımsız genel en çok satılan ürünleri döner (fallback) —
# SELECT product_id FROM best_sellers_general
# ORDER BY distinct_users DESC
# LIMIT :limit
async def get_general_bestsellers(
    db: AsyncSession, limit: int = 10
) -> list[tuple[str, str]]:
    result = await db.execute(
        select(BestSellerGeneral.product_id, Product.category_id)
        .outerjoin(Product, BestSellerGeneral.product_id == Product.product_id)
        .order_by(BestSellerGeneral.distinct_users.desc())
        .limit(limit)
    )
    return result.fetchall() # [(prod_id, cat_id), ...] şeklinde bir liste döner

# EN ÇOK SATANLAR
# kategoriye özel veya genel en çok satan ürünleri döner
# SELECT product_id, distinct_users FROM best_sellers_by_category
async def get_bestsellers(
    db: AsyncSession,
    category_id: Optional[str] = None,
    limit: int = 10,
) -> list[tuple[str, int]]:
    # eğer kategori belirtilmişse kategoriye özel çok satanlar tablosuna sorgu atar
    if category_id:
        result = await db.execute(
            select(BestSellerByCategory.product_id, BestSellerByCategory.distinct_users,)
            .where(BestSellerByCategory.category_id == category_id)
            .order_by(BestSellerByCategory.distinct_users.desc())
            .limit(limit)
        )
    # eğer kategori belirtilmemişse genel çok satanlar tablosuna sorgu atar
    else:
        result = await db.execute(
            select(BestSellerGeneral.product_id, BestSellerGeneral.distinct_users,)
            .order_by(BestSellerGeneral.distinct_users.desc())
            .limit(limit)
        )
    # fetchall() ile tüm eşleşen satırları bir liste içinde tuple olarak [(product_id, count), ...] döner.
    return result.fetchall()