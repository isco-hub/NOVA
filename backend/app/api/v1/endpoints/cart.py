from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from decimal import Decimal
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.models.coupon import Coupon
from app.schemas.cart import CartResponse, CartItemResponse, AddToCartRequest, UpdateCartItemRequest, ApplyCouponRequest

router = APIRouter()


async def get_or_create_cart(user: User, db: AsyncSession) -> Cart:
    result = await db.execute(select(Cart).where(Cart.user_id == user.id))
    cart = result.scalar_one_or_none()
    if not cart:
        cart = Cart(user_id=user.id)
        db.add(cart)
        await db.flush()
    return cart


def build_cart_response(cart: Cart) -> CartResponse:
    items = []
    subtotal = Decimal("0")
    for item in cart.items:
        product_name = item.product.name if item.product else ""
        product_image = ""
        if item.product and item.product.images:
            primary = [img for img in item.product.images if img.is_primary]
            product_image = primary[0].url if primary else item.product.images[0].url
        items.append(CartItemResponse(
            id=str(item.id), product_id=str(item.product_id),
            variant_id=str(item.variant_id) if item.variant_id else None,
            quantity=item.quantity, price=item.price,
            product_name=product_name, product_image=product_image,
            product_slug=item.product.slug if item.product else None,
        ))
        subtotal += item.price * item.quantity
    return CartResponse(
        id=str(cart.id), items=items, subtotal=subtotal,
        total=subtotal, item_count=sum(i.quantity for i in cart.items),
    )


@router.get("")
async def get_cart(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart = await get_or_create_cart(user, db)
    return build_cart_response(cart)


@router.post("/items")
async def add_to_cart(
    data: AddToCartRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart = await get_or_create_cart(user, db)
    product_result = await db.execute(select(Product).where(Product.id == data.product_id, Product.is_active == True))
    product = product_result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    existing = [i for i in cart.items if str(i.product_id) == data.product_id and str(i.variant_id or "") == str(data.variant_id or "")]
    if existing:
        existing[0].quantity += data.quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id, product_id=product.id,
            variant_id=data.variant_id, quantity=data.quantity, price=product.price,
        )
        db.add(cart_item)
        cart.items.append(cart_item)
    await db.flush()
    return build_cart_response(cart)


@router.put("/items/{item_id}")
async def update_cart_item(
    item_id: str, data: UpdateCartItemRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart = await get_or_create_cart(user, db)
    item = next((i for i in cart.items if str(i.id) == item_id), None)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    if data.quantity <= 0:
        await db.delete(item)
    else:
        item.quantity = data.quantity
    await db.flush()
    return build_cart_response(cart)


@router.delete("/items/{item_id}")
async def remove_cart_item(
    item_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart = await get_or_create_cart(user, db)
    item = next((i for i in cart.items if str(i.id) == item_id), None)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    await db.delete(item)
    await db.flush()
    return build_cart_response(cart)


@router.delete("")
async def clear_cart(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    cart = await get_or_create_cart(user, db)
    for item in list(cart.items):
        await db.delete(item)
    await db.flush()
    return build_cart_response(cart)
