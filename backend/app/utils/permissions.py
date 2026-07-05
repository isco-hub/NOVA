from typing import List, Optional
from app.models.user import User


def has_permission(user: User, permission: str) -> bool:
    if user.is_superuser:
        return True
    if user.role and user.role.permissions:
        return permission in user.role.permissions
    return False


def has_any_permission(user: User, permissions: List[str]) -> bool:
    return any(has_permission(user, p) for p in permissions)


def has_all_permissions(user: User, permissions: List[str]) -> bool:
    return all(has_permission(user, p) for p in permissions)


PERMISSIONS = {
    "products:create": "Create products",
    "products:read": "Read products",
    "products:update": "Update products",
    "products:delete": "Delete products",
    "orders:create": "Create orders",
    "orders:read": "Read orders",
    "orders:update": "Update orders",
    "users:create": "Create users",
    "users:read": "Read users",
    "users:update": "Update users",
    "users:delete": "Delete users",
    "coupons:create": "Create coupons",
    "coupons:read": "Read coupons",
    "coupons:update": "Update coupons",
    "coupons:delete": "Delete coupons",
    "reviews:moderate": "Moderate reviews",
    "settings:read": "Read settings",
    "settings:update": "Update settings",
}
