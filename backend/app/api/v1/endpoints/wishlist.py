from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.wishlist import Wishlist, WishlistItem
from app.models.product import Product
from app.schemas.wishlist import WishlistResponse, WishlistItemResponse, WishlistCreate, AddToWishlistRequest

router = APIRouter()


@router.get("")
async def list_wishlists(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Wishlist).where(Wishlist.user_id == user.id))
    wishlists = result.scalars().all()
    return [WishlistResponse(
        id=str(w.id), name=w.name, is_public=w.is_public,
        items=[WishlistItemResponse(
            id=str(i.id), product_id=str(i.product_id),
            product_name=i.product.name if i.product else None,
            product_price=str(i.product.price) if i.product else None,
            product_image=next((img.url for img in i.product.images if img.is_primary), None) if i.product and i.product.images else None,
            product_slug=i.product.slug if i.product else None,
            created_at=i.created_at,
        ) for i in w.items],
        item_count=len(w.items),
        created_at=w.created_at, updated_at=w.updated_at,
    ) for w in wishlists]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_wishlist(
    data: WishlistCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    wishlist = Wishlist(user_id=user.id, name=data.name, is_public=data.is_public)
    db.add(wishlist)
    await db.flush()
    return WishlistResponse(id=str(wishlist.id), name=wishlist.name, is_public=wishlist.is_public, items=[], item_count=0, created_at=wishlist.created_at, updated_at=wishlist.updated_at)


@router.post("/{wishlist_id}/items")
async def add_to_wishlist(
    wishlist_id: str, data: AddToWishlistRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Wishlist).where(Wishlist.id == wishlist_id, Wishlist.user_id == user.id))
    wishlist = result.scalar_one_or_none()
    if not wishlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist not found")
    existing = [i for i in wishlist.items if str(i.product_id) == data.product_id]
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Product already in wishlist")
    item = WishlistItem(wishlist_id=wishlist.id, product_id=data.product_id)
    db.add(item)
    return {"success": True, "message": "Added to wishlist"}


@router.delete("/{wishlist_id}/items/{item_id}")
async def remove_from_wishlist(
    wishlist_id: str, item_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(WishlistItem).where(WishlistItem.id == item_id, WishlistItem.wishlist_id == wishlist_id))
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    await db.delete(item)
    return {"success": True}


@router.delete("/{wishlist_id}")
async def delete_wishlist(
    wishlist_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Wishlist).where(Wishlist.id == wishlist_id, Wishlist.user_id == user.id))
    wishlist = result.scalar_one_or_none()
    if not wishlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist not found")
    await db.delete(wishlist)
    return {"success": True}
