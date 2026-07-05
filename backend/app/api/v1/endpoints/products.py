from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.deps import get_current_admin_user, get_optional_user
from app.models.product import Product, ProductImage, ProductVariant, Category, Brand
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductImageResponse, ProductVariantResponse,
)

router = APIRouter()


@router.get("")
async def list_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    brand: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    in_stock: Optional[bool] = Query(None),
    is_featured: Optional[bool] = Query(None),
    sort_by: Optional[str] = Query("created_at"),
    sort_order: Optional[str] = Query("desc"),
):
    query = select(Product).where(Product.is_active == True).options(
        selectinload(Product.images),
        selectinload(Product.variants),
        selectinload(Product.category),
        selectinload(Product.brand),
    )
    if category:
        query = query.where(Product.category_id == category)
    if brand:
        query = query.where(Product.brand_id == brand)
    if search:
        query = query.where(
            Product.name.ilike(f"%{search}%") |
            Product.description.ilike(f"%{search}%") |
            Product.sku.ilike(f"%{search}%")
        )
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if in_stock:
        query = query.where(Product.quantity > 0)
    if is_featured is not None:
        query = query.where(Product.is_featured == is_featured)
    sort_column = getattr(Product, sort_by, Product.created_at)
    sort_method = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    query = query.order_by(sort_method)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    products = result.scalars().all()
    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size),
    )


@router.get("/{slug}")
async def get_product(slug: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(Product).options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.category),
            selectinload(Product.brand),
        ).where(Product.slug == slug)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return ProductResponse.model_validate(product)


@router.post("", dependencies=[Depends(get_current_admin_user)], status_code=status.HTTP_201_CREATED)
async def create_product(data: ProductCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    product = Product(**data.model_dump())
    db.add(product)
    await db.flush()
    result = await db.execute(
        select(Product).options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.category),
            selectinload(Product.brand),
        ).where(Product.id == product.id)
    )
    product = result.scalar_one()
    return ProductResponse.model_validate(product)


@router.put("/{product_id}", dependencies=[Depends(get_current_admin_user)])
async def update_product(
    product_id: str, data: ProductUpdate, db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(Product).options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.category),
            selectinload(Product.brand),
        ).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(product, key, value)
    await db.flush()
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", dependencies=[Depends(get_current_admin_user)])
async def delete_product(product_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    await db.delete(product)
    return {"success": True, "message": "Product deleted"}


@router.get("/{slug}/related")
async def get_related_products(slug: str, db: Annotated[AsyncSession, Depends(get_db)], limit: int = Query(6)):
    result = await db.execute(select(Product).where(Product.slug == slug))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    query = select(Product).options(
        selectinload(Product.images),
        selectinload(Product.variants),
        selectinload(Product.category),
        selectinload(Product.brand),
    ).where(
        Product.is_active == True,
        Product.id != product.id,
        or_(Product.category_id == product.category_id, Product.brand_id == product.brand_id),
    ).limit(limit)
    result = await db.execute(query)
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]
