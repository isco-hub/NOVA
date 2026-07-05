from typing import Optional, List, Dict
import logging

from sqlalchemy import select, or_, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Product, ProductVariant, ProductImage, Category, Brand
from app.utils.pagination import paginate
from app.utils.helpers import generate_slug, generate_sku
from app.core.cache import redis_cache

logger = logging.getLogger(__name__)


class ProductService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_products(
        self, page: int = 1, per_page: int = 20,
        sort_by: str = "created_at", sort_order: str = "desc",
        search: Optional[str] = None, category_id: Optional[int] = None,
        brand_id: Optional[int] = None, min_price: Optional[float] = None,
        max_price: Optional[float] = None, is_active: Optional[bool] = None,
        is_featured: Optional[bool] = None,
    ) -> dict:
        filters = []
        if category_id:
            filters.append(Product.category_id == category_id)
        if brand_id:
            filters.append(Product.brand_id == brand_id)
        if min_price is not None:
            filters.append(Product.price >= min_price)
        if max_price is not None:
            filters.append(Product.price <= max_price)
        if is_active is not None:
            filters.append(Product.is_active == is_active)
        if is_featured is not None:
            filters.append(Product.is_featured == is_featured)

        search_dict = {}
        if search:
            search_dict["name"] = search
            search_dict["sku"] = search

        return await paginate(
            self.db, Product, page, per_page, sort_by, sort_order,
            filters=filters, search=search_dict if search else None,
        )

    async def get_product_by_slug(self, slug: str) -> Optional[Product]:
        result = await self.db.execute(
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.brand),
                selectinload(Product.variants),
                selectinload(Product.images),
            )
            .where(Product.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_product_by_id(self, product_id: int) -> Optional[Product]:
        result = await self.db.execute(
            select(Product)
            .options(
                selectinload(Product.category),
                selectinload(Product.brand),
                selectinload(Product.variants),
                selectinload(Product.images),
            )
            .where(Product.id == product_id)
        )
        return result.scalar_one_or_none()

    async def create_product(self, data: dict) -> Product:
        slug = data.get("slug") or generate_slug(data["name"])
        sku = data.get("sku") or generate_sku(data["name"])

        product = Product(
            name=data["name"],
            slug=slug,
            description=data.get("description"),
            short_description=data.get("short_description"),
            sku=sku,
            price=data["price"],
            compare_price=data.get("compare_price"),
            cost_price=data.get("cost_price"),
            quantity=data.get("quantity", 0),
            is_active=data.get("is_active", True),
            is_featured=data.get("is_featured", False),
            is_digital=data.get("is_digital", False),
            weight=data.get("weight"),
            length=data.get("length"),
            width=data.get("width"),
            height=data.get("height"),
            metadata=data.get("metadata"),
            category_id=data.get("category_id"),
            brand_id=data.get("brand_id"),
            vendor_id=data.get("vendor_id"),
        )
        self.db.add(product)
        await self.db.flush()

        if data.get("variants"):
            for v in data["variants"]:
                variant = ProductVariant(
                    product_id=product.id,
                    name=v["name"],
                    sku=v.get("sku") or generate_sku(product.name, product.id),
                    price=v.get("price"),
                    quantity=v.get("quantity", 0),
                    attributes=v.get("attributes"),
                )
                self.db.add(variant)

        if data.get("images"):
            for idx, img in enumerate(data["images"]):
                image = ProductImage(
                    product_id=product.id,
                    url=img["url"],
                    alt_text=img.get("alt_text"),
                    is_primary=img.get("is_primary", idx == 0),
                    sort_order=img.get("sort_order", idx),
                )
                self.db.add(image)

        await self.db.flush()
        await redis_cache.clear_pattern("product:*")
        return product

    async def update_product(self, product_id: int, data: dict) -> Optional[Product]:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            return None

        for key, value in data.items():
            if value is not None and hasattr(product, key):
                setattr(product, key, value)

        await self.db.flush()
        await redis_cache.clear_pattern("product:*")
        return product

    async def delete_product(self, product_id: int) -> bool:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            return False
        await self.db.delete(product)
        await self.db.flush()
        await redis_cache.clear_pattern("product:*")
        return True

    async def get_related_products(self, product_id: int, limit: int = 6) -> List[Product]:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product:
            return []

        related = await self.db.execute(
            select(Product)
            .where(
                and_(
                    Product.category_id == product.category_id,
                    Product.id != product_id,
                    Product.is_active == True,
                )
            )
            .limit(limit)
        )
        return list(related.scalars().all())

    async def add_product_image(self, product_id: int, image_data: dict) -> ProductImage:
        image = ProductImage(product_id=product_id, **image_data)
        self.db.add(image)
        await self.db.flush()
        return image

    async def delete_product_image(self, image_id: int) -> bool:
        result = await self.db.execute(
            select(ProductImage).where(ProductImage.id == image_id)
        )
        image = result.scalar_one_or_none()
        if not image:
            return False
        await self.db.delete(image)
        await self.db.flush()
        return True

    async def get_categories(self, parent_id: Optional[int] = None) -> List[Category]:
        filters = [Category.is_active == True]
        if parent_id is not None:
            filters.append(Category.parent_id == parent_id)
        else:
            filters.append(Category.parent_id.is_(None))

        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(and_(*filters))
            .order_by(Category.sort_order)
        )
        return list(result.scalars().all())

    async def get_category_tree(self) -> List[Category]:
        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(Category.parent_id.is_(None))
            .order_by(Category.sort_order)
        )
        return list(result.scalars().all())

    async def get_category_by_slug(self, slug: str) -> Optional[Category]:
        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(Category.slug == slug)
        )
        return result.scalar_one_or_none()

    async def create_category(self, data: dict) -> Category:
        slug = data.get("slug") or generate_slug(data["name"])
        category = Category(slug=slug, **{k: v for k, v in data.items() if k != "slug"})
        self.db.add(category)
        await self.db.flush()
        return category

    async def update_category(self, category_id: int, data: dict) -> Optional[Category]:
        result = await self.db.execute(
            select(Category).where(Category.id == category_id)
        )
        category = result.scalar_one_or_none()
        if not category:
            return None
        for key, value in data.items():
            if value is not None:
                setattr(category, key, value)
        await self.db.flush()
        return category

    async def delete_category(self, category_id: int) -> bool:
        result = await self.db.execute(
            select(Category).where(Category.id == category_id)
        )
        category = result.scalar_one_or_none()
        if not category:
            return False
        await self.db.delete(category)
        await self.db.flush()
        return True

    async def get_brands(self) -> List[Brand]:
        result = await self.db.execute(
            select(Brand).where(Brand.is_active == True)
        )
        return list(result.scalars().all())

    async def create_brand(self, data: dict) -> Brand:
        slug = data.get("slug") or generate_slug(data["name"])
        brand = Brand(slug=slug, **{k: v for k, v in data.items() if k != "slug"})
        self.db.add(brand)
        await self.db.flush()
        return brand
