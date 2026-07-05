from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_factory
from app.models.product import Product, ProductImage
from app.models.order import Order, OrderItem
from app.models.user import User
from app.api.graphql.types import ProductType, ProductImageType, OrderType, OrderItemType, UserType


async def get_products(page: int = 1, page_size: int = 20, category: Optional[str] = None) -> List[ProductType]:
    async with async_session_factory() as db:
        query = select(Product).where(Product.is_active == True)
        if category:
            query = query.where(Product.category_id == category)
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        products = []
        for p in result.scalars().all():
            images = [ProductImageType(id=str(img.id), url=img.url, alt_text=img.alt_text, is_primary=img.is_primary) for img in p.images]
            products.append(ProductType(
                id=str(p.id), name=p.name, slug=p.slug, description=p.description,
                price=float(p.price), compare_price=float(p.compare_price) if p.compare_price else None,
                quantity=p.quantity, is_active=p.is_active, is_featured=p.is_featured,
                average_rating=p.average_rating, review_count=p.review_count,
                images=images, category_name=p.category.name if p.category else None,
                brand_name=p.brand.name if p.brand else None,
            ))
        return products


async def get_product(slug: str) -> Optional[ProductType]:
    async with async_session_factory() as db:
        result = await db.execute(select(Product).where(Product.slug == slug))
        p = result.scalar_one_or_none()
        if not p:
            return None
        images = [ProductImageType(id=str(img.id), url=img.url, alt_text=img.alt_text, is_primary=img.is_primary) for img in p.images]
        return ProductType(
            id=str(p.id), name=p.name, slug=p.slug, description=p.description,
            price=float(p.price), compare_price=float(p.compare_price) if p.compare_price else None,
            quantity=p.quantity, is_active=p.is_active, is_featured=p.is_featured,
            average_rating=p.average_rating, review_count=p.review_count,
            images=images, category_name=p.category.name if p.category else None,
            brand_name=p.brand.name if p.brand else None,
        )


async def get_orders(page: int = 1, page_size: int = 20) -> List[OrderType]:
    async with async_session_factory() as db:
        query = select(Order).order_by(Order.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        orders = []
        for o in result.scalars().all():
            items = [OrderItemType(id=str(i.id), product_name=i.product_name, unit_price=float(i.unit_price), quantity=i.quantity, total_price=float(i.total_price)) for i in o.items]
            orders.append(OrderType(
                id=str(o.id), order_number=o.order_number, status=o.status.value if hasattr(o.status, 'value') else o.status,
                total=float(o.total), currency=o.currency,
                payment_status=o.payment_status.value if hasattr(o.payment_status, 'value') else o.payment_status,
                created_at=o.created_at.isoformat(), items=items,
            ))
        return orders


async def get_order(order_id: str) -> Optional[OrderType]:
    async with async_session_factory() as db:
        result = await db.execute(select(Order).where(Order.id == order_id))
        o = result.scalar_one_or_none()
        if not o:
            return None
        items = [OrderItemType(id=str(i.id), product_name=i.product_name, unit_price=float(i.unit_price), quantity=i.quantity, total_price=float(i.total_price)) for i in o.items]
        return OrderType(
            id=str(o.id), order_number=o.order_number, status=o.status.value if hasattr(o.status, 'value') else o.status,
            total=float(o.total), currency=o.currency,
            payment_status=o.payment_status.value if hasattr(o.payment_status, 'value') else o.payment_status,
            created_at=o.created_at.isoformat(), items=items,
        )


async def get_current_user_info() -> Optional[UserType]:
    return None
