from typing import Optional, List
import logging

from sqlalchemy import select, and_, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.notification import Notification
from app.utils.pagination import paginate
from app.core.cache import redis_cache

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_notifications(self, user_id: int, page: int = 1,
                                     per_page: int = 20) -> dict:
        filters = [Notification.user_id == user_id]
        return await paginate(
            self.db, Notification, page, per_page,
            sort_by="created_at", sort_order="desc",
            filters=filters,
        )

    async def create_notification(self, user_id: int, type: str,
                                  title: str, message: Optional[str] = None,
                                  data: Optional[dict] = None) -> Notification:
        notification = Notification(
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            data=data,
        )
        self.db.add(notification)
        await self.db.flush()

        await redis_cache.delete(f"notifications:unread:{user_id}")
        return notification

    async def mark_as_read(self, notification_id: int, user_id: int) -> Notification:
        result = await self.db.execute(
            select(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.user_id == user_id,
                )
            )
        )
        notification = result.scalar_one_or_none()
        if not notification:
            raise ValueError("Notification not found")

        notification.is_read = True
        from datetime import datetime, timezone
        notification.read_at = datetime.now(timezone.utc)
        await self.db.flush()

        await redis_cache.delete(f"notifications:unread:{user_id}")
        return notification

    async def mark_all_as_read(self, user_id: int) -> int:
        result = await self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False,
                )
            )
        )
        count = result.scalar() or 0

        await self.db.execute(
            update(Notification)
            .where(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False,
                )
            )
            .values(is_read=True)
        )
        await self.db.flush()

        await redis_cache.delete(f"notifications:unread:{user_id}")
        return count

    async def get_unread_count(self, user_id: int) -> int:
        cache_key = f"notifications:unread:{user_id}"
        cached = await redis_cache.get(cache_key)
        if cached is not None:
            return cached

        result = await self.db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False,
                )
            )
        )
        count = result.scalar() or 0
        await redis_cache.set(cache_key, count, expire=60)
        return count

    async def delete_notification(self, notification_id: int, user_id: int) -> bool:
        result = await self.db.execute(
            select(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.user_id == user_id,
                )
            )
        )
        notification = result.scalar_one_or_none()
        if not notification:
            return False
        await self.db.delete(notification)
        await self.db.flush()
        await redis_cache.delete(f"notifications:unread:{user_id}")
        return True
