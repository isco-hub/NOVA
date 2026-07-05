from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


class WishlistItemResponse(BaseModel):
    id: str
    product_id: str
    product_name: Optional[str] = None
    product_price: Optional[str] = None
    product_image: Optional[str] = None
    product_slug: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WishlistResponse(BaseModel):
    id: str
    name: str
    is_public: bool
    items: List[WishlistItemResponse] = []
    item_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WishlistCreate(BaseModel):
    name: str = "Default Wishlist"
    is_public: bool = False


class AddToWishlistRequest(BaseModel):
    product_id: str
