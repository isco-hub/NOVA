from datetime import datetime, timedelta, date, timezone
from typing import Optional, List
import logging

from sqlalchemy import select, and_, func, case, extract
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.product import Product
from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment

logger = logging.getLogger(__name__)


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_dashboard_stats(self) -> dict:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        total_users = await self.db.execute(select(func.count(User.id)))
        total_products = await self.db.execute(select(func.count(Product.id)))
        total_orders = await self.db.execute(select(func.count(Order.id)))

        revenue_result = await self.db.execute(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                Order.status != OrderStatus.CANCELLED.value
            )
        )
        total_revenue = float(revenue_result.scalar())

        active_users = await self.db.execute(
            select(func.count(User.id)).where(User.is_active == True)
        )

        pending_orders = await self.db.execute(
            select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING.value)
        )

        low_stock = await self.db.execute(
            select(func.count(Product.id)).where(
                and_(Product.quantity > 0, Product.quantity <= 5)
            )
        )

        new_users = await self.db.execute(
            select(func.count(User.id)).where(User.created_at >= today_start)
        )

        return {
            "total_users": total_users.scalar() or 0,
            "total_products": total_products.scalar() or 0,
            "total_orders": total_orders.scalar() or 0,
            "total_revenue": round(total_revenue, 2),
            "active_users_today": active_users.scalar() or 0,
            "pending_orders": pending_orders.scalar() or 0,
            "low_stock_products": low_stock.scalar() or 0,
            "new_users_today": new_users.scalar() or 0,
        }

    async def get_revenue_data(self, days: int = 30) -> dict:
        start_date = datetime.now(timezone.utc) - timedelta(days=days)

        daily = await self.db.execute(
            select(
                func.date(Order.created_at).label("date"),
                func.coalesce(func.sum(Order.total), 0).label("revenue"),
                func.count(Order.id).label("orders"),
            )
            .where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at))
        )

        total_revenue = await self.db.execute(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
        )

        return {
            "daily": [{"date": str(row[0]), "revenue": float(row[1]), "orders": row[2]} for row in daily.all()],
            "total_revenue": float(total_revenue.scalar()),
        }

    async def get_orders_summary(self) -> dict:
        statuses = [s.value for s in OrderStatus]
        summary = {}
        for status in statuses:
            result = await self.db.execute(
                select(func.count(Order.id)).where(Order.status == status)
            )
            summary[status] = result.scalar() or 0
        summary["total"] = sum(summary.values())
        return summary

    async def get_top_products(self, limit: int = 10) -> List[dict]:
        result = await self.db.execute(
            select(
                Product.id,
                Product.name,
                Product.slug,
                func.coalesce(func.sum(OrderItem.quantity), 0).label("total_sold"),
                func.coalesce(func.sum(OrderItem.total_price), 0).label("total_revenue"),
            )
            .outerjoin(OrderItem, OrderItem.product_id == Product.id)
            .group_by(Product.id, Product.name, Product.slug)
            .order_by(desc("total_sold"))
            .limit(limit)
        )
        return [
            {
                "id": row[0],
                "name": row[1],
                "slug": row[2],
                "total_sold": row[3],
                "total_revenue": float(row[4]),
            }
            for row in result.all()
        ]

    async def get_sales_analytics(self, days: int = 30) -> dict:
        start_date = datetime.now(timezone.utc) - timedelta(days=days)

        daily_result = await self.db.execute(
            select(
                func.date(Order.created_at).label("date"),
                func.coalesce(func.sum(Order.total), 0).label("revenue"),
                func.count(Order.id).label("orders"),
            )
            .where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at))
        )

        category_result = await self.db.execute(
            select(
                Product.category_id,
                func.coalesce(func.sum(OrderItem.total_price), 0).label("revenue"),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
            .group_by(Product.category_id)
        )

        return {
            "daily_sales": [
                {"date": str(row[0]), "revenue": float(row[1]), "orders": row[2]}
                for row in daily_result.all()
            ],
            "revenue_by_category": [
                {"category_id": row[0], "revenue": float(row[1])}
                for row in category_result.all()
            ],
        }

    async def get_inventory_analytics(self) -> dict:
        total = await self.db.execute(select(func.count(Product.id)))

        active = await self.db.execute(
            select(func.count(Product.id)).where(Product.is_active == True)
        )

        out_of_stock = await self.db.execute(
            select(func.count(Product.id)).where(Product.quantity == 0)
        )

        low_stock = await self.db.execute(
            select(func.count(Product.id)).where(
                and_(Product.quantity > 0, Product.quantity <= 5)
            )
        )

        value_result = await self.db.execute(
            select(func.coalesce(func.sum(Product.price * Product.quantity), 0))
        )

        return {
            "total_products": total.scalar() or 0,
            "active_products": active.scalar() or 0,
            "out_of_stock": out_of_stock.scalar() or 0,
            "low_stock": low_stock.scalar() or 0,
            "total_inventory_value": float(value_result.scalar()),
        }

    async def get_overview(self, days: int = 30) -> dict:
        start_date = datetime.now(timezone.utc) - timedelta(days=days)

        customers = await self.db.execute(
            select(func.count(func.distinct(Order.user_id))).where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
        )

        revenue = await self.db.execute(
            select(func.coalesce(func.sum(Order.total), 0)).where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
        )

        orders = await self.db.execute(
            select(func.count(Order.id)).where(
                and_(
                    Order.created_at >= start_date,
                    Order.status != OrderStatus.CANCELLED.value,
                )
            )
        )

        total_revenue = float(revenue.scalar())
        total_orders = orders.scalar() or 0
        total_customers = customers.scalar() or 0

        return {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "total_customers": total_customers,
            "avg_order_value": round(total_revenue / total_orders, 2) if total_orders else 0,
            "period_start": start_date.date(),
            "period_end": datetime.now(timezone.utc).date(),
        }
