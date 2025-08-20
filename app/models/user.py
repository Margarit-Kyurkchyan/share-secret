from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Index, String

from app.core.db import Base
from app.core.enums import UserRole


class User(Base):
    __tablename__ = "users"

    id = Column(String(255), primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    role = Column(String(64), nullable=False, default=UserRole.USER)

    __table_args__ = (Index("idx_users_is_active", "is_active"),)
