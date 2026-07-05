from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.deps import get_current_user, get_current_admin_user
from app.models.user import User
from app.schemas.user import (
    UserResponse, UserUpdate, UserListResponse, UserStatusUpdate, UserRoleUpdate,
)

router = APIRouter()


@router.get("/me")
async def get_me(user: Annotated[User, Depends(get_current_user)]):
    return UserResponse.model_validate(user)


@router.put("/me")
async def update_me(
    data: UserUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    await db.flush()
    return UserResponse.model_validate(user)


@router.get("", dependencies=[Depends(get_current_admin_user)])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    is_active: bool = Query(None),
):
    query = select(User)
    if search:
        query = query.where(User.email.ilike(f"%{search}%") | User.first_name.ilike(f"%{search}%") | User.last_name.ilike(f"%{search}%"))
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    users = result.scalars().all()
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total or 0, page=page, page_size=page_size,
        total_pages=-(-(total or 0) // page_size),
    )


@router.get("/{user_id}", dependencies=[Depends(get_current_admin_user)])
async def get_user(user_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)


@router.put("/{user_id}/status", dependencies=[Depends(get_current_admin_user)])
async def update_user_status(
    user_id: str, data: UserStatusUpdate, db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.is_active = data.is_active
    return UserResponse.model_validate(user)
