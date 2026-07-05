from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.deps import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.review import Review
from app.models.product import Product
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse, ReviewListResponse, ReviewApproveRequest

router = APIRouter()


@router.get("/product/{product_id}")
async def get_product_reviews(
    product_id: str, db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
):
    query = select(Review).where(Review.product_id == product_id, Review.is_approved == True)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(Review.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    reviews = result.scalars().all()
    avg = await db.scalar(select(func.avg(Review.rating)).where(Review.product_id == product_id, Review.is_approved == True))
    return ReviewListResponse(
        items=[ReviewResponse.model_validate(r) for r in reviews],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size), average_rating=float(avg or 0),
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_review(
    data: ReviewCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    existing = await db.execute(
        select(Review).where(Review.product_id == data.product_id, Review.user_id == user.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already reviewed this product")
    product = await db.get(Product, data.product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    review = Review(product_id=data.product_id, user_id=user.id, order_id=data.order_id,
                     rating=data.rating, title=data.title, content=data.content, is_verified=True)
    db.add(review)
    await db.flush()
    reviews = await db.execute(select(func.avg(Review.rating), func.count(Review.id)).where(Review.product_id == data.product_id))
    avg, count = reviews.one()
    product.average_rating = float(avg or 0)
    product.review_count = count or 0
    return ReviewResponse.model_validate(review)


@router.put("/{review_id}")
async def update_review(
    review_id: str, data: ReviewUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Review).where(Review.id == review_id, Review.user_id == user.id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(review, key, value)
    return ReviewResponse.model_validate(review)


@router.delete("/{review_id}")
async def delete_review(
    review_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Review).where(Review.id == review_id, Review.user_id == user.id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    await db.delete(review)
    return {"success": True}


@router.put("/{review_id}/approve", dependencies=[Depends(get_current_admin_user)])
async def approve_review(review_id: str, data: ReviewApproveRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Review).where(Review.id == review_id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    review.is_approved = data.is_approved
    return ReviewResponse.model_validate(review)


@router.get("/pending", dependencies=[Depends(get_current_admin_user)])
async def get_pending_reviews(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Review).where(Review.is_approved == False).order_by(Review.created_at.desc()))
    return [ReviewResponse.model_validate(r) for r in result.scalars().all()]
