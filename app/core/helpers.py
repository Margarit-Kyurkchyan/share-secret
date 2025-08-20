from typing import Iterable

from app.core.enums import UserRole
from app.core.permissions import ROLE_PERMISSIONS, Permission
from app.models import User


def has_role(user: User, allowed: Iterable[UserRole]) -> bool:
    return user.role in set(allowed)


def has_permission(user: User, perm: Permission) -> bool:
    allowed = ROLE_PERMISSIONS.get(user.role, set())
    return perm in allowed
