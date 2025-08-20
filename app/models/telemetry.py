from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, String, Text

from app.core.db import Base
from app.core.enums import SecretEventReason


class SecretEvent(Base):
    __tablename__ = "secret_events"

    id = Column(String, primary_key=True, index=True)
    secret_id = Column(String(64), nullable=True)
    action = Column(String(64), nullable=False)
    ts = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    ip_hash = Column(String(64), nullable=False)
    ip_prefix = Column(String(64), nullable=False)
    ua_raw = Column(Text, nullable=False)
    ua_browser = Column(String(64), nullable=False)
    ua_os = Column(String(64), nullable=False)
    ua_device = Column(String(64), nullable=False)
    success = Column(Boolean, default=True)
    reason = Column(String(64), nullable=False, default=SecretEventReason.NONE)
    country_code = Column(String(2), nullable=True)
    city = Column(String(128), nullable=True)
