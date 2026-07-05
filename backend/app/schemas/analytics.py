from typing import Optional, List, Any
from decimal import Decimal
from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_revenue: Decimal
    total_orders: int
    total_products: int
    total_users: int
    pending_orders: int
    low_stock_products: int
    revenue_today: Decimal
    orders_today: int
    new_users_today: int
    conversion_rate: float


class RevenueChart(BaseModel):
    labels: List[str]
    data: List[float]
    currency: str = "USD"


class OrderSummary(BaseModel):
    status: str
    count: int
    total: Decimal


class TopProduct(BaseModel):
    id: str
    name: str
    sold_count: int
    revenue: Decimal
    image: Optional[str]


class RecentOrder(BaseModel):
    id: str
    order_number: str
    user_name: str
    total: Decimal
    status: str
    created_at: str


class SalesAnalytics(BaseModel):
    daily: List[dict]
    weekly: List[dict]
    monthly: List[dict]
    total_revenue: Decimal
    total_orders: int
    average_order_value: Decimal
    growth_percentage: float


class InventoryAnalytics(BaseModel):
    total_products: int
    total_stock: int
    low_stock_count: int
    out_of_stock_count: int
    low_stock_products: List[dict]
    out_of_stock_products: List[dict]
    inventory_value: Decimal


class CustomerSegmentation(BaseModel):
    segments: List[dict]
    total_customers: int
