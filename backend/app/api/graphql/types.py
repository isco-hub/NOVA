import strawberry
from strawberry import field
from typing import Optional, List
from dataclasses import field as dataclass_field
from datetime import datetime


@strawberry.type
class ProductImageType:
    id: str
    url: str
    alt_text: Optional[str]
    is_primary: bool


@strawberry.type
class ProductType:
    id: str
    name: str
    slug: str
    description: Optional[str]
    price: float
    compare_price: Optional[float]
    quantity: int
    is_active: bool
    is_featured: bool
    average_rating: float
    review_count: int
    images: List[ProductImageType] = field(default_factory=list)
    category_name: Optional[str] = None
    brand_name: Optional[str] = None


@strawberry.type
class OrderItemType:
    id: str
    product_name: str
    unit_price: float
    quantity: int
    total_price: float


@strawberry.type
class OrderType:
    id: str
    order_number: str
    status: str
    total: float
    currency: str
    payment_status: str
    created_at: str
    items: List[OrderItemType] = field(default_factory=list)


@strawberry.type
class UserType:
    id: str
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    is_active: bool
    is_verified: bool
