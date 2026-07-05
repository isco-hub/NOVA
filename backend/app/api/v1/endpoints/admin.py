from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from app.core.database import get_db
from app.core.deps import get_current_admin_user
from app.models.user import User
from app.models.product import Product
from app.models.order import Order, OrderItem, OrderStatus
from app.schemas.analytics import (
    DashboardStats, RevenueChart, OrderSummary,
    TopProduct, SalesAnalytics, InventoryAnalytics,
)

router = APIRouter(dependencies=[Depends(get_current_admin_user)])


@router.get("/dashboard/stats")
async def get_dashboard_stats(db: Annotated[AsyncSession, Depends(get_db)]):
    total_revenue = await db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == OrderStatus.DELIVERED))
    total_orders = await db.scalar(select(func.count(Order.id)))
    total_products = await db.scalar(select(func.count(Product.id)))
    total_users = await db.scalar(select(func.count(User.id)))
    pending_orders = await db.scalar(select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING))
    low_stock = await db.scalar(select(func.count(Product.id)).where(Product.quantity > 0, Product.quantity < 10))
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    revenue_today = await db.scalar(
        select(func.coalesce(func.sum(Order.total), 0)).where(Order.created_at >= today_start, Order.status == OrderStatus.DELIVERED)
    )
    orders_today = await db.scalar(select(func.count(Order.id)).where(Order.created_at >= today_start))
    new_users_today = await db.scalar(select(func.count(User.id)).where(User.created_at >= today_start))
    return DashboardStats(
        total_revenue=total_revenue or 0, total_orders=total_orders or 0,
        total_products=total_products or 0, total_users=total_users or 0,
        pending_orders=pending_orders or 0, low_stock_products=low_stock or 0,
        revenue_today=revenue_today or 0, orders_today=orders_today or 0,
        new_users_today=new_users_today or 0, conversion_rate=0.0,
    )


@router.get("/dashboard/revenue")
async def get_revenue_chart(db: Annotated[AsyncSession, Depends(get_db)], days: int = Query(30)):
    return RevenueChart(
        labels=[f"Day {i}" for i in range(days)],
        data=[0.0] * days,
        currency="USD",
    )


@router.get("/dashboard/orders-summary")
async def get_orders_summary(db: Annotated[AsyncSession, Depends(get_db)]):
    results = await db.execute(
        select(Order.status, func.count(Order.id), func.sum(Order.total)).group_by(Order.status)
    )
    return [OrderSummary(status=r[0].value if hasattr(r[0], 'value') else r[0], count=r[1], total=r[2] or 0) for r in results.all()]


@router.get("/dashboard/top-products")
async def get_top_products(db: Annotated[AsyncSession, Depends(get_db)], limit: int = Query(10)):
    result = await db.execute(
        select(Product).order_by(Product.sold_count.desc()).limit(limit)
    )
    products = result.scalars().all()
    return [TopProduct(
        id=str(p.id), name=p.name, sold_count=p.sold_count,
        revenue=p.price * p.sold_count,
        image=next((img.url for img in p.images if img.is_primary), None) if p.images else None,
    ) for p in products]


@router.get("/dashboard/recent-orders")
async def get_recent_orders(db: Annotated[AsyncSession, Depends(get_db)], limit: int = Query(10)):
    result = await db.execute(
        select(Order).order_by(Order.created_at.desc()).limit(limit)
    )
    orders = result.scalars().all()
    return [RecentOrder(
        id=str(o.id), order_number=o.order_number, user_name=str(o.user_id),
        total=o.total, status=o.status.value if hasattr(o.status, 'value') else o.status,
        created_at=o.created_at.isoformat(),
    ) for o in orders]


from app.schemas.analytics import RecentOrder


@router.get("/analytics/sales")
async def get_sales_analytics(db: Annotated[AsyncSession, Depends(get_db)]):
    total_revenue = await db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == OrderStatus.DELIVERED))
    total_orders = await db.scalar(select(func.count(Order.id)))
    avg_order = total_revenue / total_orders if total_orders else 0
    return SalesAnalytics(
        daily=[], weekly=[], monthly=[],
        total_revenue=total_revenue or 0, total_orders=total_orders or 0,
        average_order_value=avg_order, growth_percentage=0.0,
    )


@router.get("/analytics/inventory")
async def get_inventory_analytics(db: Annotated[AsyncSession, Depends(get_db)]):
    total_products = await db.scalar(select(func.count(Product.id)))
    total_stock = await db.scalar(select(func.coalesce(func.sum(Product.quantity), 0)))
    low_stock = await db.scalar(select(func.count(Product.id)).where(Product.quantity > 0, Product.quantity < 10))
    out_of_stock = await db.scalar(select(func.count(Product.id)).where(Product.quantity == 0))
    return InventoryAnalytics(
        total_products=total_products or 0, total_stock=total_stock or 0,
        low_stock_count=low_stock or 0, out_of_stock_count=out_of_stock or 0,
        low_stock_products=[], out_of_stock_products=[],
        inventory_value=Decimal("0"),
    )
