from datetime import datetime

from pydantic import BaseModel

from app.core.config import settings


class ShareResponse(BaseModel):
    share_id: str
    expires_at: datetime | None
    max_views: int


class ShareCreate(BaseModel):
    content_type: str
    text_content: str | None = None
    max_views: int = 1
    expires_in: int = settings.DEFAULT_EXPIRES_IN
    password: str | None = None


class ShareViewResponse(BaseModel):
    needs_password: bool
    content_type: str
    content: str | None = None
    file_name: str | None = None
    file_mime_type: str | None = None
    expires_at: datetime | None = None
    current_views: int
    max_views: int
    will_be_deleted: bool = False
