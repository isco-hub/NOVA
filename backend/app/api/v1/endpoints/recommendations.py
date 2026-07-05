from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.deps import get_optional_user
from app.models.user import User
from app.models.product import Product
from app.schemas.product import ProductResponse

router = APIRouter()


@router.get("/personalized")
async def get_personalized_recommendations(
    user: Annotated[User | None, Depends(get_optional_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(10, ge=1, le=50),
):
    query = select(Product).options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category), selectinload(Product.brand)).where(Product.is_active == True, Product.is_featured == True).order_by(desc(Product.sold_count)).limit(limit)
    result = await db.execute(query)
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]


@router.get("/trending")
async def get_trending(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(10, ge=1, le=50),
):
    result = await db.execute(
        select(Product).options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category), selectinload(Product.brand)).where(Product.is_active == True).order_by(desc(Product.sold_count), desc(Product.review_count)).limit(limit)
    )
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]


@router.get("/similar/{product_id}")
async def get_similar_products(
    product_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(6, ge=1, le=20),
):
    product = await db.get(Product, product_id)
    if not product:
        return []
    query = select(Product).options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category), selectinload(Product.brand)).where(
        Product.is_active == True, Product.id != product_id,
        Product.category_id == product.category_id,
    ).limit(limit)
    result = await db.execute(query)
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]


@router.get("/frequently-bought")
async def get_frequently_bought(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(6, ge=1, le=20),
):
    result = await db.execute(
        select(Product).options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category), selectinload(Product.brand)).where(Product.is_active == True).order_by(desc(Product.sold_count)).limit(limit)
    )
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]


@router.get("/recently-viewed")
async def get_recently_viewed(
    user: Annotated[User | None, Depends(get_optional_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(10, ge=1, le=50),
):
    result = await db.execute(
        select(Product).options(selectinload(Product.images), selectinload(Product.variants), selectinload(Product.category), selectinload(Product.brand)).where(Product.is_active == True, Product.is_featured == True).limit(limit)
    )
    return [ProductResponse.model_validate(p) for p in result.scalars().all()]
