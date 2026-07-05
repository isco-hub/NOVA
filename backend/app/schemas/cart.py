from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class CartItemResponse(BaseModel):
    id: str
    product_id: str
    variant_id: Optional[str] = None
    quantity: int
    price: Decimal
    product_name: Optional[str] = None
    product_image: Optional[str] = None
    product_slug: Optional[str] = None

    model_config = {"from_attributes": True}


class CartResponse(BaseModel):
    id: str
    items: List[CartItemResponse] = []
    subtotal: Decimal = 0
    discount: Decimal = 0
    total: Decimal = 0
    item_count: int = 0
    coupon_code: Optional[str] = None

    model_config = {"from_attributes": True}


class AddToCartRequest(BaseModel):
    product_id: str
    variant_id: Optional[str] = None
    quantity: int = 1


class UpdateCartItemRequest(BaseModel):
    quantity: int


class ApplyCouponRequest(BaseModel):
    code: str
