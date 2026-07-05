from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.notification import Notification
from app.schemas.notification import NotificationResponse, NotificationListResponse, UnreadCountResponse

router = APIRouter()


@router.get("")
async def list_notifications(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
):
    query = select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc())
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    unread = await db.scalar(
        select(func.count()).select_from(select(Notification).where(Notification.user_id == user.id, Notification.is_read == False).subquery())
    )
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    notifications = result.scalars().all()
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(n) for n in notifications],
        total=total or 0, page=page, page_size=page_size,
        unread_count=unread or 0,
    )


@router.get("/unread-count")
async def get_unread_count(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    count = await db.scalar(
        select(func.count()).select_from(select(Notification).where(Notification.user_id == user.id, Notification.is_read == False).subquery())
    )
    return UnreadCountResponse(count=count or 0)


@router.put("/{notification_id}/read")
async def mark_as_read(
    notification_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notification.is_read = True
    from datetime import datetime, timezone
    notification.read_at = datetime.now(timezone.utc)
    return {"success": True}


@router.put("/read-all")
async def mark_all_as_read(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    from datetime import datetime, timezone
    await db.execute(
        update(Notification).where(Notification.user_id == user.id, Notification.is_read == False).values(
            is_read=True, read_at=datetime.now(timezone.utc)
        )
    )
    return {"success": True}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    await db.delete(notification)
    return {"success": True}
