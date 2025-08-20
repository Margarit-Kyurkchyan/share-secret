import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.migrations import run_migrations
from app.services.auth import AuthService
from app.services.security import SecurityService
from app.services.shares import ShareService
from app.services.stats import StatsService
from app.services.telemetry import TelemetryService
from app.services.users import UserService
from app.tasks import CleanupScheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logging.info("🚀 Starting application…")
    run_migrations()

    security = SecurityService()
    app.state.security = security
    app.state.stats = StatsService()
    app.state.telemetry = TelemetryService(ip_salt=settings.IP_HASH_SALT)
    app.state.user_service = UserService()
    app.state.auth_service = AuthService()
    app.state.share_service = ShareService(security_service=security)
    app.state.scheduler = CleanupScheduler()

    if settings.AUTO_DELETE_EXPIRED_SHARES:
        app.state.scheduler.start()
        logging.info("🧹 Cleanup scheduler started")

    try:
        yield
    finally:
        logging.info("🛑 Shutting down application…")
        if settings.AUTO_DELETE_EXPIRED_SHARES:
            try:
                app.state.scheduler.shutdown()
                logging.info("🧹 Cleanup scheduler stopped")
            except Exception:
                logging.exception("Error while stopping scheduler")
