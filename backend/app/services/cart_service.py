from typing import Optional, List
import logging
import uuid

from sqlalchemy import select, and_, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.models.coupon import Coupon

logger = logging.getLogger(__name__)


class CartService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_cart(self, user_id: Optional[int] = None,
                                 session_id: Optional[str] = None) -> Cart:
        if user_id:
            result = await self.db.execute(
                select(Cart)
                .options(selectinload(Cart.items), selectinload(Cart.coupon))
                .where(Cart.user_id == user_id)
            )
            cart = result.scalar_one_or_none()
            if cart:
                return cart

        if session_id:
            result = await self.db.execute(
                select(Cart)
                .options(selectinload(Cart.items), selectinload(Cart.coupon))
                .where(Cart.session_id == session_id)
            )
            cart = result.scalar_one_or_none()
            if cart:
                if user_id and not cart.user_id:
                    cart.user_id = user_id
                    await self.db.flush()
                return cart

        cart = Cart(
            user_id=user_id,
            session_id=session_id or str(uuid.uuid4()),
        )
        self.db.add(cart)
        await self.db.flush()
        return cart

    async def add_item(self, cart_id: int, product_id: int,
                       quantity: int = 1,
                       variant_id: Optional[int] = None) -> CartItem:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = result.scalar_one_or_none()
        if not product or not product.is_active:
            raise ValueError("Product not found or inactive")

        if product.available_quantity < quantity:
            raise ValueError("Insufficient stock")

        existing = await self.db.execute(
            select(CartItem).where(
                and_(
                    CartItem.cart_id == cart_id,
                    CartItem.product_id == product_id,
                    CartItem.variant_id == variant_id,
                )
            )
        )
        existing_item = existing.scalar_one_or_none()
        if existing_item:
            existing_item.quantity += quantity
            item = existing_item
        else:
            price = product.price
            item = CartItem(
                cart_id=cart_id,
                product_id=product_id,
                variant_id=variant_id,
                quantity=quantity,
                price=price,
            )
            self.db.add(item)

        await self.db.flush()
        return item

    async def update_item_quantity(self, item_id: int, quantity: int) -> CartItem:
        result = await self.db.execute(
            select(CartItem).where(CartItem.id == item_id)
        )
        item = result.scalar_one_or_none()
        if not item:
            raise ValueError("Cart item not found")

        if quantity <= 0:
            await self.db.delete(item)
            await self.db.flush()
            return item

        product_result = await self.db.execute(
            select(Product).where(Product.id == item.product_id)
        )
        product = product_result.scalar_one_or_none()
        if product and product.available_quantity < quantity:
            raise ValueError("Insufficient stock")

        item.quantity = quantity
        await self.db.flush()
        return item

    async def remove_item(self, item_id: int) -> bool:
        result = await self.db.execute(
            select(CartItem).where(CartItem.id == item_id)
        )
        item = result.scalar_one_or_none()
        if not item:
            return False
        await self.db.delete(item)
        await self.db.flush()
        return True

    async def clear_cart(self, cart_id: int) -> None:
        await self.db.execute(
            delete(CartItem).where(CartItem.cart_id == cart_id)
        )
        await self.db.flush()

    async def apply_coupon(self, cart_id: int, code: str) -> dict:
        cart = await self.db.execute(
            select(Cart).options(selectinload(Cart.items)).where(Cart.id == cart_id)
        )
        cart = cart.scalar_one_or_none()
        if not cart:
            raise ValueError("Cart not found")

        coupon_result = await self.db.execute(
            select(Coupon).where(Coupon.code == code)
        )
        coupon = coupon_result.scalar_one_or_none()
        if not coupon:
            raise ValueError("Coupon not found")

        now = datetime.now(timezone.utc)
        if not coupon.is_active:
            raise ValueError("Coupon is inactive")
        if coupon.usage_limit and coupon.used_count >= coupon.usage_limit:
            raise ValueError("Coupon usage limit reached")
        if coupon.starts_at and now < coupon.starts_at:
            raise ValueError("Coupon not yet active")
        if coupon.expires_at and now > coupon.expires_at:
            raise ValueError("Coupon has expired")

        subtotal = sum(item.price * item.quantity for item in cart.items)
        if coupon.min_order_amount and subtotal < coupon.min_order_amount:
            raise ValueError(f"Minimum order amount of {coupon.min_order_amount} required")

        cart.coupon_id = coupon.id
        await self.db.flush()

        if coupon.discount_type == "percentage":
            discount = subtotal * (coupon.discount_value / 100)
            if coupon.max_discount:
                discount = min(discount, coupon.max_discount)
        else:
            discount = coupon.discount_value

        total = subtotal - discount
        return {"code": code, "discount": discount, "subtotal": subtotal, "total": max(0, total)}

    async def remove_coupon(self, cart_id: int) -> None:
        cart = await self.db.execute(
            select(Cart).where(Cart.id == cart_id)
        )
        cart = cart.scalar_one_or_none()
        if cart:
            cart.coupon_id = None
            await self.db.flush()

    async def get_cart_with_details(self, cart_id: int) -> Cart:
        result = await self.db.execute(
            select(Cart)
            .options(
                selectinload(Cart.items),
                selectinload(Cart.coupon),
            )
            .where(Cart.id == cart_id)
        )
        return result.scalar_one_or_none()
