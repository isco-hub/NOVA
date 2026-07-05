from datetime import datetime, timezone
from typing import Optional, List
import logging

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.coupon import Coupon
from app.utils.pagination import paginate

logger = logging.getLogger(__name__)


class CouponService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_coupons(self, page: int = 1, per_page: int = 20) -> dict:
        return await paginate(self.db, Coupon, page, per_page)

    async def get_coupon_by_id(self, coupon_id: int) -> Optional[Coupon]:
        result = await self.db.execute(
            select(Coupon).where(Coupon.id == coupon_id)
        )
        return result.scalar_one_or_none()

    async def get_coupon_by_code(self, code: str) -> Optional[Coupon]:
        result = await self.db.execute(
            select(Coupon).where(Coupon.code == code.upper())
        )
        return result.scalar_one_or_none()

    async def create_coupon(self, data: dict) -> Coupon:
        coupon = Coupon(code=data["code"].upper(), **{k: v for k, v in data.items() if k != "code"})
        self.db.add(coupon)
        await self.db.flush()
        return coupon

    async def update_coupon(self, coupon_id: int, data: dict) -> Optional[Coupon]:
        result = await self.db.execute(
            select(Coupon).where(Coupon.id == coupon_id)
        )
        coupon = result.scalar_one_or_none()
        if not coupon:
            return None
        for key, value in data.items():
            if value is not None:
                setattr(coupon, key, value)
        await self.db.flush()
        return coupon

    async def delete_coupon(self, coupon_id: int) -> bool:
        result = await self.db.execute(
            select(Coupon).where(Coupon.id == coupon_id)
        )
        coupon = result.scalar_one_or_none()
        if not coupon:
            return False
        await self.db.delete(coupon)
        await self.db.flush()
        return True

    async def validate_coupon(self, code: str, order_amount: Optional[float] = None) -> dict:
        coupon = await self.get_coupon_by_code(code)
        if not coupon:
            return {"valid": False, "message": "Coupon not found"}

        now = datetime.now(timezone.utc)
        if not coupon.is_active:
            return {"valid": False, "message": "Coupon is inactive"}
        if coupon.usage_limit and coupon.used_count >= coupon.usage_limit:
            return {"valid": False, "message": "Coupon usage limit reached"}
        if coupon.starts_at and now < coupon.starts_at:
            return {"valid": False, "message": "Coupon is not yet active"}
        if coupon.expires_at and now > coupon.expires_at:
            return {"valid": False, "message": "Coupon has expired"}
        if order_amount and coupon.min_order_amount and order_amount < coupon.min_order_amount:
            return {
                "valid": False,
                "message": f"Minimum order amount of ${coupon.min_order_amount:.2f} required",
            }

        discount = 0
        if order_amount:
            if coupon.discount_type == "percentage":
                discount = order_amount * (coupon.discount_value / 100)
                if coupon.max_discount:
                    discount = min(discount, coupon.max_discount)
            else:
                discount = coupon.discount_value

        return {
            "valid": True,
            "coupon": coupon,
            "discount_amount": discount,
            "message": "Coupon is valid",
        }
