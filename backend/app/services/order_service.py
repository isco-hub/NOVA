from datetime import datetime, timezone
from typing import Optional, List, Tuple
import logging

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus
from app.models.product import Product, ProductVariant
from app.models.cart import Cart, CartItem
from app.models.coupon import Coupon
from app.models.address import Address
from app.models.payment import Payment
from app.models.shipping import Shipping
from app.utils.pagination import paginate
from app.utils.helpers import generate_order_number

logger = logging.getLogger(__name__)


class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_order(self, user_id: int, items_data: list,
                           shipping_address_id: int,
                           billing_address_id: Optional[int] = None,
                           notes: Optional[str] = None,
                           coupon_code: Optional[str] = None) -> Order:
        shipping_result = await self.db.execute(
            select(Address).where(
                and_(Address.id == shipping_address_id, Address.user_id == user_id)
            )
        )
        if not shipping_result.scalar_one_or_none():
            raise ValueError("Invalid shipping address")

        order = Order(
            order_number=generate_order_number(),
            user_id=user_id,
            status=OrderStatus.PENDING.value,
            shipping_address_id=shipping_address_id,
            billing_address_id=billing_address_id or shipping_address_id,
            notes=notes,
            currency="USD",
            payment_status=PaymentStatus.PENDING.value,
        )
        self.db.add(order)
        await self.db.flush()

        subtotal = 0
        for item in items_data:
            product_result = await self.db.execute(
                select(Product).where(Product.id == item["product_id"])
            )
            product = product_result.scalar_one_or_none()
            if not product or not product.is_active:
                raise ValueError(f"Product {item['product_id']} not found or inactive")

            if product.available_quantity < item["quantity"]:
                raise ValueError(f"Insufficient stock for {product.name}")

            unit_price = product.price
            if item.get("variant_id"):
                variant_result = await self.db.execute(
                    select(ProductVariant).where(
                        and_(
                            ProductVariant.id == item["variant_id"],
                            ProductVariant.product_id == product.id,
                        )
                    )
                )
                variant = variant_result.scalar_one_or_none()
                if variant:
                    unit_price = variant.price or product.price

            total_price = unit_price * item["quantity"]
            subtotal += total_price

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                variant_id=item.get("variant_id"),
                product_name=product.name,
                product_sku=product.sku,
                unit_price=unit_price,
                quantity=item["quantity"],
                total_price=total_price,
            )
            self.db.add(order_item)

            product.reserved_quantity += item["quantity"]
            product.sold_count += item["quantity"]

        shipping_cost = await self._calculate_shipping(subtotal)
        tax_amount = subtotal * 0.08
        discount_amount = 0

        if coupon_code:
            coupon_result = await self.db.execute(
                select(Coupon).where(Coupon.code == coupon_code)
            )
            coupon = coupon_result.scalar_one_or_none()
            if coupon and self._validate_coupon(coupon, subtotal):
                if coupon.discount_type == "percentage":
                    discount_amount = subtotal * (coupon.discount_value / 100)
                    if coupon.max_discount:
                        discount_amount = min(discount_amount, coupon.max_discount)
                else:
                    discount_amount = coupon.discount_value
                coupon.used_count += 1
                order.coupon_id = coupon.id

        total = subtotal + shipping_cost + tax_amount - discount_amount

        order.subtotal = subtotal
        order.shipping_cost = shipping_cost
        order.tax_amount = tax_amount
        order.discount_amount = discount_amount
        order.total = total

        await self.db.flush()

        logger.info(f"Order created: {order.order_number} (total: {total})")
        return order

    async def get_user_orders(self, user_id: int, page: int = 1,
                              per_page: int = 20) -> dict:
        filters = [Order.user_id == user_id]
        return await paginate(
            self.db, Order, page, per_page,
            filters=filters,
        )

    async def get_order_by_id(self, order_id: int, user_id: Optional[int] = None) -> Optional[Order]:
        query = select(Order).options(
            selectinload(Order.items),
            selectinload(Order.payments),
            selectinload(Order.shipping),
        ).where(Order.id == order_id)

        if user_id:
            query = query.where(Order.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def cancel_order(self, order_id: int, user_id: int,
                           reason: Optional[str] = None) -> Order:
        result = await self.db.execute(
            select(Order).where(
                and_(Order.id == order_id, Order.user_id == user_id)
            )
        )
        order = result.scalar_one_or_none()
        if not order:
            raise ValueError("Order not found")

        if order.status not in [OrderStatus.PENDING.value, OrderStatus.CONFIRMED.value]:
            raise ValueError("Order cannot be cancelled in current status")

        order.status = OrderStatus.CANCELLED.value
        if reason:
            order.notes = (order.notes or "") + f"\nCancellation reason: {reason}"

        items_result = await self.db.execute(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        for item in items_result.scalars().all():
            product_result = await self.db.execute(
                select(Product).where(Product.id == item.product_id)
            )
            product = product_result.scalar_one_or_none()
            if product:
                product.reserved_quantity = max(0, product.reserved_quantity - item.quantity)
                product.sold_count = max(0, product.sold_count - item.quantity)

        await self.db.flush()
        return order

    async def get_all_orders(self, page: int = 1, per_page: int = 20,
                             status: Optional[str] = None,
                             payment_status: Optional[str] = None) -> dict:
        filters = []
        if status:
            filters.append(Order.status == status)
        if payment_status:
            filters.append(Order.payment_status == payment_status)
        return await paginate(self.db, Order, page, per_page, filters=filters)

    async def update_order_status(self, order_id: int, status: str) -> Order:
        result = await self.db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        if not order:
            raise ValueError("Order not found")
        order.status = status
        await self.db.flush()
        return order

    async def _calculate_shipping(self, subtotal: float) -> float:
        if subtotal >= 100:
            return 0
        return 9.99

    def _validate_coupon(self, coupon: Coupon, subtotal: float) -> bool:
        now = datetime.now(timezone.utc)
        if not coupon.is_active:
            return False
        if coupon.usage_limit and coupon.used_count >= coupon.usage_limit:
            return False
        if coupon.starts_at and now < coupon.starts_at:
            return False
        if coupon.expires_at and now > coupon.expires_at:
            return False
        if coupon.min_order_amount and subtotal < coupon.min_order_amount:
            return False
        return True
