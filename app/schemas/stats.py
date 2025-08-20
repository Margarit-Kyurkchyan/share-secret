from datetime import datetime

from pydantic import BaseModel

from app.core.enums import SecretStatus, SortBy, SortDir


class StatsSummary(BaseModel):
    total_gen: int
    total_open: int
    today_gen: int
    today_open: int
    top_browsers: dict[str, int]


class LiveEvent(BaseModel):
    id: str
    ts: datetime | None = None
    ip: str
    action: str
    ua_browser: str
    ua_os: str
    ua_device: str
    success: bool
    reason: str | None = None


class LiveEventsPayload(BaseModel):
    recent: list[LiveEvent]
    t: datetime


class SecretListItem(BaseModel):
    id: str
    content_type: str
    created_at: datetime
    expires_at: datetime | None = None
    has_password: bool
    status: SecretStatus
    views: int
    max_views: int
    ttl: int | None = None


class SecretListResponse(BaseModel):
    items: list[SecretListItem]
    limit: int
    offset: int
    sort_by: SortBy
    sort_dir: SortDir
    status: SecretStatus | None = None
    count: int
