from typing import Optional, List
import logging

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_password_hash
from app.models.user import User, Role
from app.utils.pagination import paginate

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        result = await self.db.execute(
            select(User).options(selectinload(User.role)).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).options(selectinload(User.role)).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_users(
        self, page: int = 1, per_page: int = 20,
        sort_by: str = "created_at", sort_order: str = "desc",
        search: Optional[str] = None, is_active: Optional[bool] = None,
    ) -> dict:
        filters = []
        if is_active is not None:
            filters.append(User.is_active == is_active)
        search_dict = {}
        if search:
            search_dict["email"] = search
            search_dict["first_name"] = search
            search_dict["last_name"] = search

        return await paginate(
            self.db, User, page, per_page, sort_by, sort_order,
            filters=filters, search=search_dict if search else None,
        )

    async def update_user(self, user_id: int, data: dict) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return None

        for key, value in data.items():
            if value is not None and hasattr(user, key):
                setattr(user, key, value)

        await self.db.flush()
        return user

    async def update_user_role(self, user_id: int, role_id: int) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return None

        role_result = await self.db.execute(
            select(Role).where(Role.id == role_id)
        )
        role = role_result.scalar_one_or_none()
        if not role:
            raise ValueError("Role not found")

        user.role_id = role.id
        await self.db.flush()
        return user

    async def update_user_status(self, user_id: int, is_active: bool) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return None
        user.is_active = is_active
        await self.db.flush()
        return user

    async def delete_user(self, user_id: int) -> bool:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False
        await self.db.delete(user)
        await self.db.flush()
        return True

    async def create_role(self, data: dict) -> Role:
        role = Role(**data)
        self.db.add(role)
        await self.db.flush()
        return role

    async def get_roles(self) -> List[Role]:
        result = await self.db.execute(select(Role))
        return list(result.scalars().all())
