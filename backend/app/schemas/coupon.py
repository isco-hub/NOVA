from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel


class CouponCreate(BaseModel):
    code: str
    description: Optional[str] = None
    discount_type: str
    discount_value: Decimal
    min_order_amount: Optional[Decimal] = None
    max_discount: Optional[Decimal] = None
    usage_limit: int = 0
    is_active: bool = True
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class CouponUpdate(BaseModel):
    description: Optional[str] = None
    discount_type: Optional[str] = None
    discount_value: Optional[Decimal] = None
    min_order_amount: Optional[Decimal] = None
    max_discount: Optional[Decimal] = None
    usage_limit: Optional[int] = None
    is_active: Optional[bool] = None
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class CouponResponse(BaseModel):
    id: str
    code: str
    description: Optional[str]
    discount_type: str
    discount_value: Decimal
    min_order_amount: Optional[Decimal]
    max_discount: Optional[Decimal]
    usage_limit: int
    used_count: int
    is_active: bool
    starts_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class CouponListResponse(BaseModel):
    items: List[CouponResponse]
    total: int
    page: int
    page_size: int


class ValidateCouponRequest(BaseModel):
    code: str
    order_amount: Optional[Decimal] = None


class ValidateCouponResponse(BaseModel):
    valid: bool
    coupon: Optional[CouponResponse] = None
    discount_amount: Optional[Decimal] = None
    message: Optional[str] = None
