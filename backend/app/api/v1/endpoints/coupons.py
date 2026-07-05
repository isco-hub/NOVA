from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone
from decimal import Decimal
from app.core.database import get_db
from app.core.deps import get_current_admin_user
from app.models.coupon import Coupon, DiscountType
from app.schemas.coupon import CouponCreate, CouponUpdate, CouponResponse, CouponListResponse, ValidateCouponRequest, ValidateCouponResponse

router = APIRouter()


@router.get("", dependencies=[Depends(get_current_admin_user)])
async def list_coupons(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
):
    query = select(Coupon).order_by(Coupon.created_at.desc())
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    coupons = result.scalars().all()
    return CouponListResponse(
        items=[CouponResponse.model_validate(c) for c in coupons],
        total=total or 0, page=page, page_size=page_size,
    )


@router.post("", dependencies=[Depends(get_current_admin_user)], status_code=status.HTTP_201_CREATED)
async def create_coupon(data: CouponCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    coupon = Coupon(**data.model_dump())
    db.add(coupon)
    await db.flush()
    return CouponResponse.model_validate(coupon)


@router.get("/{coupon_id}", dependencies=[Depends(get_current_admin_user)])
async def get_coupon(coupon_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = result.scalar_one_or_none()
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found")
    return CouponResponse.model_validate(coupon)


@router.put("/{coupon_id}", dependencies=[Depends(get_current_admin_user)])
async def update_coupon(coupon_id: str, data: CouponUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = result.scalar_one_or_none()
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(coupon, key, value)
    return CouponResponse.model_validate(coupon)


@router.delete("/{coupon_id}", dependencies=[Depends(get_current_admin_user)])
async def delete_coupon(coupon_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Coupon).where(Coupon.id == coupon_id))
    coupon = result.scalar_one_or_none()
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found")
    await db.delete(coupon)
    return {"success": True}


@router.post("/validate")
async def validate_coupon(data: ValidateCouponRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(Coupon).where(Coupon.code == data.code, Coupon.is_active == True))
    coupon = result.scalar_one_or_none()
    if not coupon:
        return ValidateCouponResponse(valid=False, message="Invalid coupon code")
    now = datetime.now(timezone.utc)
    if coupon.starts_at and now < coupon.starts_at:
        return ValidateCouponResponse(valid=False, message="Coupon not yet active")
    if coupon.expires_at and now > coupon.expires_at:
        return ValidateCouponResponse(valid=False, message="Coupon has expired")
    if coupon.usage_limit > 0 and coupon.used_count >= coupon.usage_limit:
        return ValidateCouponResponse(valid=False, message="Coupon usage limit reached")
    if data.order_amount and coupon.min_order_amount and data.order_amount < coupon.min_order_amount:
        return ValidateCouponResponse(valid=False, message=f"Minimum order amount is {coupon.min_order_amount}")
    discount = Decimal("0")
    if data.order_amount:
        if coupon.discount_type == DiscountType.PERCENTAGE:
            discount = data.order_amount * coupon.discount_value / Decimal("100")
            if coupon.max_discount:
                discount = min(discount, coupon.max_discount)
        else:
            discount = coupon.discount_value
    return ValidateCouponResponse(valid=True, coupon=CouponResponse.model_validate(coupon), discount_amount=discount)
