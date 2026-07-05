from typing import Optional, List
import logging

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.review import Review
from app.models.product import Product
from app.models.order import Order, OrderItem
from app.utils.pagination import paginate

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_review(self, user_id: int, product_id: int,
                            rating: int, title: Optional[str] = None,
                            content: Optional[str] = None,
                            order_id: Optional[int] = None) -> Review:
        existing = await self.db.execute(
            select(Review).where(
                and_(
                    Review.user_id == user_id,
                    Review.product_id == product_id,
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("You have already reviewed this product")

        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            raise ValueError("Product not found")

        is_verified = False
        if order_id:
            order_result = await self.db.execute(
                select(Order).where(
                    and_(
                        Order.id == order_id,
                        Order.user_id == user_id,
                        Order.status == "delivered",
                    )
                )
            )
            if order_result.scalar_one_or_none():
                is_verified = True

        review = Review(
            product_id=product_id,
            user_id=user_id,
            order_id=order_id,
            rating=rating,
            title=title,
            content=content,
            is_verified=is_verified,
            is_approved=False,
        )
        self.db.add(review)
        await self.db.flush()

        await self._update_product_rating(product_id)
        return review

    async def update_review(self, review_id: int, user_id: int, data: dict) -> Review:
        result = await self.db.execute(
            select(Review).where(
                and_(Review.id == review_id, Review.user_id == user_id)
            )
        )
        review = result.scalar_one_or_none()
        if not review:
            raise ValueError("Review not found")

        for key, value in data.items():
            if value is not None:
                setattr(review, key, value)

        await self.db.flush()
        await self._update_product_rating(review.product_id)
        return review

    async def delete_review(self, review_id: int, user_id: int) -> bool:
        result = await self.db.execute(
            select(Review).where(
                and_(Review.id == review_id, Review.user_id == user_id)
            )
        )
        review = result.scalar_one_or_none()
        if not review:
            return False
        product_id = review.product_id
        await self.db.delete(review)
        await self.db.flush()
        await self._update_product_rating(product_id)
        return True

    async def get_product_reviews(self, product_id: int, page: int = 1,
                                  per_page: int = 20) -> dict:
        filters = [Review.product_id == product_id, Review.is_approved == True]
        return await paginate(
            self.db, Review, page, per_page,
            sort_by="created_at", sort_order="desc",
            filters=filters,
        )

    async def get_pending_reviews(self, page: int = 1, per_page: int = 20) -> dict:
        filters = [Review.is_approved == False]
        return await paginate(
            self.db, Review, page, per_page,
            sort_by="created_at", sort_order="asc",
            filters=filters,
        )

    async def approve_review(self, review_id: int) -> Review:
        result = await self.db.execute(
            select(Review).where(Review.id == review_id)
        )
        review = result.scalar_one_or_none()
        if not review:
            raise ValueError("Review not found")
        review.is_approved = True
        await self.db.flush()
        return review

    async def _update_product_rating(self, product_id: int) -> None:
        stats = await self.db.execute(
            select(
                func.avg(Review.rating),
                func.count(Review.id),
            ).where(
                and_(
                    Review.product_id == product_id,
                    Review.is_approved == True,
                )
            )
        )
        row = stats.one()
        avg_rating = float(row[0] or 0)
        count = row[1] or 0

        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if product:
            product.average_rating = round(avg_rating, 2)
            product.review_count = count
            await self.db.flush()
