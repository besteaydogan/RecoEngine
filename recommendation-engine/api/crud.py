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
from unittest import result

from sqlalchemy import select, delete, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession # async veritabanı oturumu - tüm crud işlemleri bu oturum üzerinden yürütülür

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
# SELECT * FROM products
# tüm ürünleri liste olarak döndürür
async def get_all_products(db: AsyncSession, limit: int = 20, offset: int = 0) -> list[Product]:
    result = await db.execute(select(Product).limit(limit).offset(offset))
    return result.scalars().all()

# SELECT * FROM products WHERE product_id = :product_id
# bulunamazsa None döner — endpoint 404 kararını kendisi verir
# belirtilen product_id'ye sahip ürünü döndürür, yoksa None döner
async def get_product_by_id(db: AsyncSession, product_id: str) -> Product | None:
    result = await db.execute(
        select(Product).where(Product.product_id == product_id)
    )
    # sadece 1 kayıt bekler, yoksa çökmez None döner - birden fazla kayıt varsa hata verir
    return result.scalar_one_or_none()


# KULLANICI GEÇMİŞİ (user_views)
# SELECT COUNT(*) FROM user_views WHERE user_id = :user_id
# kullanıcının görüntüleme geçmişini sayfalandırarak döndürür
# Dönüş: (toplam kayıt sayısı, sayfalanmış kayıt listesi)
async def get_user_history(
    db: AsyncSession,
    user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[dict]]: # Dönüş tipini dict yaptık (kolay kullanım için)
    # Toplam sayı aynı kalır
    count_result = await db.execute(
        select(func.count()).where(UserView.user_id == user_id)
    )
    total = count_result.scalar_one()

    # JOIN işlemi: UserView ve Product birleştiriliyor
    records_result = await db.execute(
        select(UserView, Product.category_id)
        .outerjoin(Product, UserView.product_id == Product.product_id)
        .where(UserView.user_id == user_id)
        .order_by(UserView.view_date.desc())
        .limit(limit)
        .offset(offset)
    )
    
    # Gelen veriyi dict listesine çeviriyoruz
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

# Kullanıcının bir ürünü görüntülediğini kaydeder — INSERT INTO user_views ...
# user_views tablosuna yeni bir kayıt ekler. view_date verilmezse DB server_default (CURRENT_TIMESTAMP) kullanır.
async def add_view_event(
    db: AsyncSession,
    user_id: str,
    product_id: str,
    view_date: Optional[datetime] = None,
) -> UserView:
    # yeni bir UserView nesnesi oluşturur
    new_view = UserView(
        user_id=user_id,
        product_id=product_id,
        **({"view_date": view_date} if view_date else {}),
    )
    db.add(new_view) # nesne session'a eklenir
    
    try:
        await db.commit() # veritabanına yazmadan önce yeni kaydı işler - ID ve timestamp gibi otomatik alanlar doldurulur
        await db.refresh(new_view) # yeni kaydın ID'si ve timestamp gibi otomatik alanları doldurulur
    except IntegrityError:
        await db.rollback() # hata durumunda işlemi geri alır
        raise ProductNotFoundError(f"Ürün '{product_id}' bulunamadı.")
    return new_view

# Kullanıcının tüm görüntüleme geçmişini siler — DELETE FROM user_views WHERE user_id = :user_id
# silinen kayıt sayısını döndürür
async def delete_user_history(db: AsyncSession, user_id: str) -> int:
    result = await db.execute(
        delete(UserView).where(UserView.user_id == user_id)
    )
    await db.commit()
    return result.rowcount

# Kullanıcının belirli bir ürüne ait görüntüleme kayıtlarını siler — DELETE FROM user_views WHERE user_id = :user_id AND product_id = :product_id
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
    return result.rowcount # etkilenen satır sayısı (silinen kayıt sayısı) döner


# ÖNERİ SİSTEMİ
# kullanıcının en çok görüntülediği ürünlerin kategorilerini döner
# JOIN: user_views → products
# SELECT p.category_id
# FROM user_views uv JOIN products p ON uv.product_id = p.product_id
# WHERE uv.user_id = :user_id
# GROUP BY p.category_id
# ORDER BY COUNT(*) DESC
# LIMIT :limit
async def get_user_top_categories(
    db: AsyncSession, user_id: str, limit: int = 3
) -> list[str]:
    result = await db.execute(
        select(Product.category_id)
        .join(UserView, UserView.product_id == Product.product_id) # kullanıcının görüntülediği ürünler ile ürün tablosunu birleştirir
        .where(UserView.user_id == user_id) # sadece belirli bir kullanıcıya ait görüntüleme kayıtlarını filtreler
        .group_by(Product.category_id) # her kategori için gruplama yapar
        .order_by(func.count().desc()) # hangi kategori en çok izlenmişse onu en üste alır.
        .limit(limit)
    )
    # fetchall() ile gelen tuple listesini tekil string listesine dönüştürür (List Comprehension).
    return [row[0] for row in result.fetchall()]
    # her demetin ilk elemanını akarak düz bir string listesi döner. Örneğin: [('electronics',), ('books',), ('clothing',)] → ['electronics', 'books', 'clothing']


# kategoriye özel en çok satılan ürünleri döner — 
# SELECT product_id FROM best_sellers_by_category 
# WHERE category_id = :category_id 
# ORDER BY distinct_users DESC 
# LIMIT :limit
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
    return result.fetchall()


# EN ÇOK SATANLAR
# kategoriye özel veya genel en çok satan ürünleri döner
# SELECT product_id, distinct_users FROM best_sellers_by_category
# WHERE category_id = :category_id
# ORDER BY distinct_users DESC
# LIMIT :limit
async def get_bestsellers(
    db: AsyncSession,
    category_id: Optional[str] = None,
    limit: int = 10,
) -> list[tuple[str, int]]:
    # eğer kategori belirtilmişse kategoriye özel çok satanlar tablosuna sorgu atar
    if category_id:
        result = await db.execute(
            select(
                BestSellerByCategory.product_id,
                BestSellerByCategory.distinct_users,
            )
            .where(BestSellerByCategory.category_id == category_id)
            .order_by(BestSellerByCategory.distinct_users.desc())
            .limit(limit)
        )
    # eğer kategori belirtilmemişse genel çok satanlar tablosuna sorgu atar
    else:
        result = await db.execute(
            select(
                BestSellerGeneral.product_id,
                BestSellerGeneral.distinct_users,
            )
            .order_by(BestSellerGeneral.distinct_users.desc())
            .limit(limit)
        )
    # fetchall() ile tüm eşleşen satırları bir liste içinde tuple olarak [(product_id, count), ...] döner.
    return result.fetchall()