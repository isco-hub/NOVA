from typing import Optional, List
import logging

from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.wishlist import Wishlist, WishlistItem
from app.models.product import Product

logger = logging.getLogger(__name__)


class WishlistService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_wishlists(self, user_id: int) -> List[Wishlist]:
        result = await self.db.execute(
            select(Wishlist)
            .options(selectinload(Wishlist.items))
            .where(Wishlist.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_wishlist_by_id(self, wishlist_id: int, user_id: Optional[int] = None) -> Optional[Wishlist]:
        query = select(Wishlist).options(
            selectinload(Wishlist.items)
        ).where(Wishlist.id == wishlist_id)

        if user_id:
            query = query.where(Wishlist.user_id == user_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def create_wishlist(self, user_id: int, name: str = "Default Wishlist",
                              is_public: bool = False) -> Wishlist:
        wishlist = Wishlist(
            user_id=user_id,
            name=name,
            is_public=is_public,
        )
        self.db.add(wishlist)
        await self.db.flush()
        return wishlist

    async def add_item(self, wishlist_id: int, product_id: int) -> WishlistItem:
        existing = await self.db.execute(
            select(WishlistItem).where(
                and_(
                    WishlistItem.wishlist_id == wishlist_id,
                    WishlistItem.product_id == product_id,
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Product already in wishlist")

        item = WishlistItem(
            wishlist_id=wishlist_id,
            product_id=product_id,
        )
        self.db.add(item)
        await self.db.flush()
        return item

    async def remove_item(self, item_id: int) -> bool:
        result = await self.db.execute(
            select(WishlistItem).where(WishlistItem.id == item_id)
        )
        item = result.scalar_one_or_none()
        if not item:
            return False
        await self.db.delete(item)
        await self.db.flush()
        return True

    async def delete_wishlist(self, wishlist_id: int, user_id: int) -> bool:
        result = await self.db.execute(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.user_id == user_id)
            )
        )
        wishlist = result.scalar_one_or_none()
        if not wishlist:
            return False
        await self.db.delete(wishlist)
        await self.db.flush()
        return True
