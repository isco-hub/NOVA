from typing import Annotated, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from app.core.database import get_db
from app.core.deps import get_current_admin_user
from app.models.product import Product
from app.schemas.product import ProductResponse, ProductSearchResponse

router = APIRouter()


@router.get("")
async def search_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str = Query("", description="Search query"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    brand: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    in_stock: Optional[bool] = Query(None),
    sort_by: Optional[str] = Query("created_at"),
    sort_order: Optional[str] = Query("desc"),
):
    query = select(Product).where(Product.is_active == True)
    if q:
        search_filter = or_(
            Product.name.ilike(f"%{q}%"),
            Product.description.ilike(f"%{q}%"),
            Product.short_description.ilike(f"%{q}%"),
            Product.sku.ilike(f"%{q}%"),
        )
        query = query.where(search_filter)
    if category:
        query = query.where(Product.category_id == category)
    if brand:
        query = query.where(Product.brand_id == brand)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if in_stock:
        query = query.where(Product.quantity > 0)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    sort_column = getattr(Product, sort_by, Product.created_at)
    sort_method = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    query = query.order_by(sort_method).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    products = result.scalars().all()
    return ProductSearchResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size),
        suggestions=[q] if q else [],
    )


@router.get("/suggest")
async def suggest_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str = Query(""),
    limit: int = Query(5, ge=1, le=20),
):
    if not q:
        return {"suggestions": []}
    result = await db.execute(
        select(Product.name).where(
            Product.is_active == True,
            Product.name.ilike(f"{q}%")
        ).limit(limit)
    )
    return {"suggestions": [r[0] for r in result.all()]}
