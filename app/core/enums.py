from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    MODERATOR = "MODERATOR"
    USER = "USER"
    SUPERADMIN = "SUPERADMIN"


class SecretEventReason(str, Enum):
    NOT_FOUND = "NOT_FOUND"
    EXPIRED = "EXPIRED"
    MAX_VIEWS = "MAX_VIEWS"
    WRONG_PASSWORD = "WRONG_PASSWORD"
    NONE = "NONE"


class SecretStatus(str, Enum):
    ACTIVE = "ACTIVE"
    OPENED = "OPENED"
    EXPIRED = "EXPIRED"


class SortBy(str, Enum):
    CREATED = "CREATED"
    EXPIRES = "EXPIRES"
    VIEWS = "VIEWS"


class SortDir(str, Enum):
    ASC = "ASC"
    DESC = "DESC"


class SecretAction(str, Enum):
    GENERATE = "GENERATE"
    OPEN = "OPEN"
