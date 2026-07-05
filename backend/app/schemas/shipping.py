from typing import Optional
from decimal import Decimal
from pydantic import BaseModel


class ShippingMethodResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    carrier: str
    price: Decimal
    estimated_days_min: int
    estimated_days_max: int


class ShippingRateRequest(BaseModel):
    address_id: str
    items_weight: Optional[float] = None
    items_value: Optional[Decimal] = None


class ShippingRateResponse(BaseModel):
    methods: list
    address: Optional[dict] = None


class ShippingTrackingResponse(BaseModel):
    carrier: Optional[str]
    tracking_number: Optional[str]
    status: str
    estimated_delivery: Optional[str]
    actual_delivery: Optional[str]
    events: list = []
