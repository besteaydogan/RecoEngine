# crud.py
# Tüm veritabanı okuma/yazma işlemleri burada toplanır.
# Endpoint'ler HTTP yönetir; crud.py veritabanını yönetir.

from datetime import datetime
from typing import Optional

from sqlalchemy import select, delete, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from api.orm_models import (
    Product,
    UserView,
    BestSellerByCategory,
    BestSellerGeneral,
)

class ProductNotFoundError(Exception):
    pass

# -------------------- ÜRÜNLER --------------------

# Mini not: Tüm ürünleri sayfalayarak döndürür (limit/offset).
async def get_all_products(db: AsyncSession, limit: int = 20, offset: int = 0) -> list[Product]:
    result = await db.execute(select(Product).limit(limit).offset(offset))
    return result.scalars().all()

# Mini not: ID'ye göre tek ürün getirir, yoksa None döner.
async def get_product_by_id(db: AsyncSession, product_id: str) -> Product | None:
    result = await db.execute(
        select(Product).where(Product.product_id == product_id)
    )
    return result.scalar_one_or_none()

# -------------------- KULLANICI GEÇMİŞİ --------------------

async def get_active_users(db: AsyncSession, limit: int = 500) -> tuple[int, list]:
    total_result = await db.execute(
        select(func.count(func.distinct(UserView.user_id)))
    )
    total = total_result.scalar_one()

    users_result = await db.execute(
        select(
            UserView.user_id,
            func.count(UserView.id).label("view_count"),
            func.max(UserView.view_date).label("last_view_date"),
        )
        .group_by(UserView.user_id)
        .order_by(func.max(UserView.view_date).desc(), UserView.user_id)
        .limit(limit)
    )
    return total, users_result.all()

# Mini not: Kullanıcının görüntüleme geçmişini sayfalar, toplam kayıt sayısıyla birlikte dict listesi döner.
async def get_user_history(
    db: AsyncSession,
    user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[dict]]:
    count_result = await db.execute(
        select(func.count()).where(UserView.user_id == user_id)
    )
    total = count_result.scalar_one()

    records_result = await db.execute(
        select(UserView, Product.category_id)
        .outerjoin(Product, UserView.product_id == Product.product_id)
        .where(UserView.user_id == user_id)
        .order_by(UserView.view_date.desc())
        .limit(limit)
        .offset(offset)
    )
    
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

# Mini not: Kullanıcının bir ürünü görüntüleme olayını ekler; ürün yoksa ProductNotFoundError fırlatır.
async def add_view_event(
    db: AsyncSession,
    user_id: str,
    product_id: str,
    view_date: Optional[datetime] = None,
) -> UserView:
    if await get_product_by_id(db, product_id) is None:
        raise ProductNotFoundError(f"Ürün '{product_id}' bulunamadı.")

    new_view = UserView(
        user_id=user_id,
        product_id=product_id,
        **({"view_date": view_date} if view_date else {}),
    )
    db.add(new_view)
    try:
        await db.commit()
        await db.refresh(new_view)
        # selectinload satırını TAMAMEN SİL
    except IntegrityError:
        await db.rollback()
        raise ProductNotFoundError(f"Ürün '{product_id}' bulunamadı.")
    return new_view

# Mini not: Kullanıcının tüm görüntüleme geçmişini siler, silinen satır sayısını döner.
async def delete_user_history(db: AsyncSession, user_id: str) -> int:
    result = await db.execute(
        delete(UserView).where(UserView.user_id == user_id)
    )
    await db.commit()
    return result.rowcount

# Mini not: Kullanıcının belirli bir ürüne ait tek görüntüleme kaydını siler.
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
    return result.rowcount

# -------------------- ÖNERİ SİSTEMİ --------------------

# Mini not: Kullanıcının en çok görüntülediği kategorileri (limit kadar) döner.
async def get_user_top_categories(
    db: AsyncSession, user_id: str, limit: int = 3
) -> list[str]:
    result = await db.execute(
        select(Product.category_id)
        .join(UserView, UserView.product_id == Product.product_id)
        .where(UserView.user_id == user_id)
        .group_by(Product.category_id)
        .order_by(func.count().desc())
        .limit(limit)
    )
    return [row[0] for row in result.fetchall()]

# Mini not: Verilen kategori listesine göre en çok satan ürünleri (product_id, category_id) döner.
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

# Mini not: Genel en çok satan ürünleri (product_id, category_id) döner (fallback).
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

# -------------------- EN ÇOK SATANLAR --------------------

# Mini not: Kategori ID verilirse o kategoriye özel, yoksa genel en çok satanları (product_id, distinct_users) döner.
async def get_bestsellers(
    db: AsyncSession,
    category_id: Optional[str] = None,
    limit: int = 10,
) -> list[tuple[str, int]]:
    if category_id:
        result = await db.execute(
            select(BestSellerByCategory.product_id, BestSellerByCategory.distinct_users)
            .where(BestSellerByCategory.category_id == category_id)
            .order_by(BestSellerByCategory.distinct_users.desc())
            .limit(limit)
        )
    else:
        result = await db.execute(
            select(BestSellerGeneral.product_id, BestSellerGeneral.distinct_users)
            .order_by(BestSellerGeneral.distinct_users.desc())
            .limit(limit)
        )
    return result.fetchall()
