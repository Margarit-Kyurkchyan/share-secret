from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Index, Integer, LargeBinary, String, Text

from app.core.db import Base


class Share(Base):
    __tablename__ = "shares"

    id = Column(String, primary_key=True, index=True)
    content_type = Column(String)
    text_content = Column(Text, nullable=True)
    file_content = Column(LargeBinary, nullable=True)
    file_name = Column(String, nullable=True)
    file_mime_type = Column(String, nullable=True)
    password_hash = Column(String, nullable=True)
    max_views = Column(Integer, default=1)
    current_views = Column(Integer, default=0)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_active = Column(Boolean, default=True)

    __table_args__ = (
        Index("ix_shares_expires_at", "expires_at"),
        Index("ix_shares_is_active", "is_active"),
    )
