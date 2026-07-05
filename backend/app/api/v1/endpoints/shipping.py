from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.order import Order
from app.models.shipping import Shipping
from app.schemas.shipping import ShippingTrackingResponse

router = APIRouter()


@router.get("/methods")
async def get_shipping_methods():
    return {
        "methods": [
            {"id": "standard", "name": "Standard Shipping", "carrier": "FedEx", "price": 5.99, "estimated_days_min": 5, "estimated_days_max": 7},
            {"id": "express", "name": "Express Shipping", "carrier": "FedEx", "price": 14.99, "estimated_days_min": 2, "estimated_days_max": 3},
            {"id": "overnight", "name": "Overnight Shipping", "carrier": "UPS", "price": 29.99, "estimated_days_min": 1, "estimated_days_max": 1},
            {"id": "free", "name": "Free Shipping", "carrier": "USPS", "price": 0.00, "estimated_days_min": 7, "estimated_days_max": 14},
        ]
    }


@router.get("/track/{order_id}")
async def track_shipping(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(Shipping).join(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    shipping = result.scalar_one_or_none()
    if not shipping:
        raise HTTPException(status_code=404, detail="Shipping info not found")
    return ShippingTrackingResponse(
        carrier=shipping.carrier, tracking_number=shipping.tracking_number,
        status=shipping.status.value, estimated_delivery=str(shipping.estimated_delivery) if shipping.estimated_delivery else None,
        actual_delivery=str(shipping.actual_delivery) if shipping.actual_delivery else None,
    )
