from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
import random
import string
from app.core.database import get_db
from app.core.deps import get_current_user, get_current_admin_user
from app.models.user import User
from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus
from app.models.cart import Cart
from app.models.coupon import Coupon
from app.schemas.order import (
    OrderResponse, OrderItemResponse, OrderListResponse,
    CreateOrderRequest, OrderStatusUpdate,
)

router = APIRouter()


def generate_order_number() -> str:
    return "NOVA-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


@router.get("")
async def list_orders(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
):
    query = select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    orders = result.scalars().all()
    return OrderListResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size),
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_order(
    data: CreateOrderRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart_result = await db.execute(select(Cart).where(Cart.user_id == user.id))
    cart = cart_result.scalar_one_or_none()
    if not cart or not cart.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")
    subtotal = sum(item.price * item.quantity for item in cart.items)
    discount = Decimal("0")
    if data.coupon_code:
        coupon_result = await db.execute(select(Coupon).where(Coupon.code == data.coupon_code, Coupon.is_active == True))
        coupon = coupon_result.scalar_one_or_none()
        if coupon:
            if coupon.discount_type == "percentage":
                discount = subtotal * coupon.discount_value / Decimal("100")
                if coupon.max_discount:
                    discount = min(discount, coupon.max_discount)
            else:
                discount = coupon.discount_value
            coupon.used_count += 1
    total = subtotal - discount
    order = Order(
        order_number=generate_order_number(),
        user_id=user.id, subtotal=subtotal, total=total,
        discount_amount=discount, shipping_address_id=data.shipping_address_id,
        billing_address_id=data.billing_address_id or data.shipping_address_id,
        notes=data.notes,
    )
    db.add(order)
    await db.flush()
    for cart_item in cart.items:
        order_item = OrderItem(
            order_id=order.id, product_id=cart_item.product_id,
            variant_id=cart_item.variant_id, product_name=cart_item.product.name if cart_item.product else "Unknown",
            product_sku=cart_item.product.sku if cart_item.product else None,
            unit_price=cart_item.price, quantity=cart_item.quantity,
            total_price=cart_item.price * cart_item.quantity,
        )
        db.add(order_item)
    for item in list(cart.items):
        await db.delete(item)
    await db.flush()
    return OrderResponse.model_validate(order)


@router.get("/{order_id}")
async def get_order(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return OrderResponse.model_validate(order)


@router.put("/{order_id}/cancel")
async def cancel_order(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status not in [OrderStatus.PENDING, OrderStatus.CONFIRMED]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order cannot be cancelled")
    order.status = OrderStatus.CANCELLED
    return OrderResponse.model_validate(order)


@router.get("/admin/all", dependencies=[Depends(get_current_admin_user)])
async def admin_list_orders(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    status_filter: str = Query(None),
):
    query = select(Order).order_by(Order.created_at.desc())
    if status_filter:
        query = query.where(Order.status == status_filter)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    orders = result.scalars().all()
    return OrderListResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size),
    )


@router.put("/{order_id}/status", dependencies=[Depends(get_current_admin_user)])
async def update_order_status(
    order_id: str, data: OrderStatusUpdate, db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    order.status = data.status
    if data.tracking_number:
        order.tracking_number = data.tracking_number
    return OrderResponse.model_validate(order)
