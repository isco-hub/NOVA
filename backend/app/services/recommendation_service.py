from typing import List, Optional
import logging
import random

from sqlalchemy import select, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Product
from app.models.order import OrderItem
from app.core.cache import redis_cache, cached

logger = logging.getLogger(__name__)


class RecommendationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_personalized(self, user_id: int, limit: int = 10) -> List[Product]:
        cache_key = f"rec:personalized:{user_id}"
        cached_ids = await redis_cache.get(cache_key)
        if cached_ids:
            result = await self.db.execute(
                select(Product).where(
                    and_(Product.id.in_(cached_ids), Product.is_active == True)
                )
            )
            return list(result.scalars().all())

        purchased_result = await self.db.execute(
            select(OrderItem.product_id, func.count(OrderItem.product_id).label("count"))
            .join(Product, OrderItem.product_id == Product.id)
            .where(Product.is_active == True)
            .group_by(OrderItem.product_id)
            .order_by(desc("count"))
            .limit(limit)
        )
        product_ids = [row[0] for row in purchased_result.all()]

        if len(product_ids) < limit:
            featured = await self.db.execute(
                select(Product.id)
                .where(and_(Product.is_active == True, Product.is_featured == True))
                .limit(limit - len(product_ids))
            )
            product_ids.extend([row[0] for row in featured.all()])

        if not product_ids:
            result = await self.db.execute(
                select(Product).where(Product.is_active == True).limit(limit)
            )
            return list(result.scalars().all())

        result = await self.db.execute(
            select(Product).where(Product.id.in_(product_ids))
        )
        products = list(result.scalars().all())

        random.shuffle(products)
        await redis_cache.set(
            cache_key, [p.id for p in products], expire=3600
        )
        return products[:limit]

    async def get_trending(self, limit: int = 10) -> List[Product]:
        cache_key = f"rec:trending:{limit}"
        cached = await redis_cache.get(cache_key)
        if cached:
            return cached

        result = await self.db.execute(
            select(Product)
            .where(Product.is_active == True)
            .order_by(desc(Product.sold_count))
            .limit(limit)
        )
        products = list(result.scalars().all())
        await redis_cache.set(cache_key, products, expire=1800)
        return products

    async def get_similar(self, product_id: int, limit: int = 6) -> List[Product]:
        cache_key = f"rec:similar:{product_id}:{limit}"
        cached = await redis_cache.get(cache_key)
        if cached:
            return cached

        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            return []

        similar = await self.db.execute(
            select(Product)
            .where(
                and_(
                    Product.category_id == product.category_id,
                    Product.id != product_id,
                    Product.is_active == True,
                )
            )
            .order_by(desc(Product.average_rating))
            .limit(limit)
        )
        products = list(similar.scalars().all())
        await redis_cache.set(cache_key, products, expire=3600)
        return products

    async def get_frequently_bought(self, product_id: int, limit: int = 6) -> List[Product]:
        cache_key = f"rec:freq:{product_id}:{limit}"
        cached = await redis_cache.get(cache_key)
        if cached:
            return cached

        order_ids_result = await self.db.execute(
            select(OrderItem.order_id).where(OrderItem.product_id == product_id).limit(50)
        )
        order_ids = [row[0] for row in order_ids_result.all()]

        if not order_ids:
            result = await self.db.execute(
                select(Product).where(Product.is_active == True).limit(limit)
            )
            products = list(result.scalars().all())
        else:
            result = await self.db.execute(
                select(Product)
                .join(OrderItem, OrderItem.product_id == Product.id)
                .where(
                    and_(
                        OrderItem.order_id.in_(order_ids),
                        Product.id != product_id,
                        Product.is_active == True,
                    )
                )
                .group_by(Product.id)
                .order_by(desc(func.count(OrderItem.id)))
                .limit(limit)
            )
            products = list(result.scalars().all())

        await redis_cache.set(cache_key, products, expire=3600)
        return products

    async def get_recently_viewed(self, user_id: int, limit: int = 10) -> List[Product]:
        cache_key = f"rec:recent:{user_id}"
        cached = await redis_cache.get(cache_key)
        if cached:
            result = await self.db.execute(
                select(Product).where(
                    and_(Product.id.in_(cached), Product.is_active == True)
                )
            )
            return list(result.scalars().all())
        return []
