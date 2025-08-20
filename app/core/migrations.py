import logging

from alembic import command
from alembic.config import Config
from app.core.config import settings


def run_migrations() -> None:
    try:
        command.upgrade(Config("alembic.ini"), "head")
        logging.info("✅ Database migrations completed")
    except Exception:
        logging.exception("❌ Migration failed")
        if not settings.DEBUG:
            raise
