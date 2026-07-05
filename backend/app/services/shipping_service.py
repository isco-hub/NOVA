from typing import Optional, List, Dict
import logging

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.shipping import Shipping
from app.models.order import Order

logger = logging.getLogger(__name__)


class ShippingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def get_shipping_methods(self) -> List[Dict]:
        return [
            {"id": "standard", "name": "Standard Shipping", "description": "5-8 business days", "estimated_days": "5-8", "price": 5.99},
            {"id": "express", "name": "Express Shipping", "description": "2-3 business days", "estimated_days": "2-3", "price": 12.99},
            {"id": "overnight", "name": "Overnight Shipping", "description": "1 business day", "estimated_days": "1", "price": 24.99},
            {"id": "free", "name": "Free Shipping", "description": "5-10 business days", "estimated_days": "5-10", "price": 0},
        ]

    async def calculate_rates(self, country: str, state: str, city: str,
                              postal_code: str, weight: Optional[float] = None,
                              subtotal: float = 0) -> List[Dict]:
        methods = self.get_shipping_methods()

        if subtotal >= 100:
            methods = [m for m in methods if m["id"] != "free"]
            methods.insert(0, {"id": "free", "name": "Free Shipping",
                               "description": "5-10 business days (Free on orders over $100)",
                               "estimated_days": "5-10", "price": 0})

        if weight and weight > 20:
            methods = [m for m in methods if m["id"] != "free"]
            for m in methods:
                m["price"] = round(m["price"] * 1.5, 2)

        return methods

    async def track_shipment(self, order_id: int) -> Optional[Dict]:
        result = await self.db.execute(
            select(Shipping).where(Shipping.order_id == order_id).order_by(Shipping.created_at.desc())
        )
        shipping = result.scalar_one_or_none()
        if not shipping:
            return None

        return {
            "carrier": shipping.carrier,
            "method": shipping.method,
            "tracking_number": shipping.tracking_number,
            "status": shipping.status,
            "estimated_delivery": shipping.estimated_delivery,
            "actual_delivery": shipping.actual_delivery,
            "events": [],
        }

    async def create_shipping(self, order_id: int, carrier: str,
                              method: str, tracking_number: Optional[str] = None,
                              cost: float = 0) -> Shipping:
        shipping = Shipping(
            order_id=order_id,
            carrier=carrier,
            method=method,
            tracking_number=tracking_number,
            status="pending",
            cost=cost,
        )
        self.db.add(shipping)
        await self.db.flush()

        order_result = await self.db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = order_result.scalar_one_or_none()
        if order:
            order.tracking_number = tracking_number
            await self.db.flush()

        return shipping
