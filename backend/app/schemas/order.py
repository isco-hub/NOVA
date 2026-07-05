from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class OrderItemResponse(BaseModel):
    id: str
    product_id: Optional[str]
    product_name: str
    product_sku: Optional[str]
    unit_price: Decimal
    quantity: int
    total_price: Decimal

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: str
    order_number: str
    status: str
    subtotal: Decimal
    shipping_cost: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total: Decimal
    currency: str
    notes: Optional[str]
    payment_status: str
    tracking_number: Optional[str]
    items: List[OrderItemResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    items: List[OrderResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CreateOrderRequest(BaseModel):
    shipping_address_id: str
    billing_address_id: Optional[str] = None
    notes: Optional[str] = None
    coupon_code: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: str
    tracking_number: Optional[str] = None
