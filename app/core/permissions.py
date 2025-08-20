from enum import Enum

from app.core.enums import UserRole


class Permission(str, Enum):
    # Secrets
    SECRET_CREATE = "secret:create"
    SECRET_OPEN = "secret:open"
    SECRET_DELETE = "secret:delete"
    SECRET_LIST = "secret:list"
    SECRET_CLEANUP = "secret:cleanup"

    # Stats / telemetry
    STATS_VIEW = "stats:view"
    EVENTS_VIEW = "events:view"

    # Users / admin
    USER_LIST = "user:list"
    USER_EDIT = "user:edit"
    USER_DELETE = "user:delete"
    ROLE_EDIT = "role:edit"


ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.ADMIN: {
        Permission.SECRET_CREATE,
        Permission.SECRET_OPEN,
        Permission.SECRET_DELETE,
        Permission.SECRET_LIST,
        Permission.SECRET_CLEANUP,
        Permission.STATS_VIEW,
        Permission.EVENTS_VIEW,
        Permission.USER_LIST,
        Permission.USER_EDIT,
        Permission.USER_DELETE,
        Permission.ROLE_EDIT,
    },
    UserRole.MODERATOR: {
        Permission.SECRET_CREATE,
        Permission.SECRET_OPEN,
        Permission.SECRET_DELETE,
        Permission.SECRET_LIST,
        Permission.SECRET_CLEANUP,
        Permission.STATS_VIEW,
        Permission.EVENTS_VIEW,
        Permission.USER_LIST,
    },
    UserRole.USER: {
        Permission.SECRET_CREATE,
        Permission.SECRET_OPEN,
    },
}
