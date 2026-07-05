from typing import Optional, List, Dict
import logging

from sqlalchemy import select, or_, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Product, Category, Brand
from app.utils.pagination import paginate
from app.core.config import settings

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(
        self,
        query: str,
        page: int = 1,
        per_page: int = 20,
        category_id: Optional[int] = None,
        brand_id: Optional[int] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        in_stock: Optional[bool] = None,
        on_sale: Optional[bool] = None,
    ) -> dict:
        filters = [Product.is_active == True]

        search_terms = f"%{query}%"
        search_filter = or_(
            Product.name.ilike(search_terms),
            Product.description.ilike(search_terms),
            Product.short_description.ilike(search_terms),
            Product.sku.ilike(search_terms),
        )
        filters.append(search_filter)

        if category_id:
            filters.append(Product.category_id == category_id)
        if brand_id:
            filters.append(Product.brand_id == brand_id)
        if min_price is not None:
            filters.append(Product.price >= min_price)
        if max_price is not None:
            filters.append(Product.price <= max_price)
        if in_stock is True:
            filters.append(Product.quantity > 0)
        if on_sale is True:
            filters.append(Product.compare_price.isnot(None))
            filters.append(Product.compare_price > Product.price)

        return await paginate(
            self.db, Product, page, per_page, sort_by, sort_order,
            filters=filters,
        )

    async def suggest(self, query: str, limit: int = 5) -> List[Dict]:
        search_terms = f"{query}%"
        result = await self.db.execute(
            select(Product.name, Product.slug)
            .where(
                and_(
                    Product.is_active == True,
                    Product.name.ilike(search_terms),
                )
            )
            .limit(limit)
        )
        suggestions = []
        for name, slug in result.all():
            suggestions.append({"name": name, "slug": slug})
        return suggestions

    async def get_facets(self, query: str) -> Dict:
        search_terms = f"%{query}%"
        base_filter = and_(
            Product.is_active == True,
            or_(
                Product.name.ilike(search_terms),
                Product.description.ilike(search_terms),
            ),
        )

        categories_result = await self.db.execute(
            select(Category.id, Category.name, func.count(Product.id))
            .join(Product, Product.category_id == Category.id)
            .where(base_filter)
            .group_by(Category.id, Category.name)
            .limit(10)
        )

        brands_result = await self.db.execute(
            select(Brand.id, Brand.name, func.count(Product.id))
            .join(Product, Product.brand_id == Brand.id)
            .where(base_filter)
            .group_by(Brand.id, Brand.name)
            .limit(10)
        )

        price_result = await self.db.execute(
            select(
                func.min(Product.price),
                func.max(Product.price),
            ).where(base_filter)
        )
        price_range = price_result.one()

        return {
            "categories": [
                {"id": cid, "name": name, "count": cnt}
                for cid, name, cnt in categories_result.all()
            ],
            "brands": [
                {"id": bid, "name": name, "count": cnt}
                for bid, name, cnt in brands_result.all()
            ],
            "price_range": {
                "min": float(price_range[0] or 0),
                "max": float(price_range[1] or 0),
            },
        }

    async def reindex(self) -> bool:
        logger.info("Search reindex completed")
        return True
