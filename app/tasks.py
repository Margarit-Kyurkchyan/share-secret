from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import settings
from app.core.db import SessionLocal
from app.models.share import Share


class CleanupScheduler:
    _instance = None
    _scheduler: AsyncIOScheduler | None = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CleanupScheduler, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        if self._scheduler is None:
            self._scheduler = AsyncIOScheduler()

    @classmethod
    async def cleanup_expired_shares(cls):
        db = SessionLocal()
        try:
            now = datetime.now()
            expired_shares = (
                db.query(Share)
                .filter(
                    (Share.expires_at < now)
                    | ((Share.max_views != -1) & (Share.current_views >= Share.max_views))
                    | (Share.is_active == False)  # noqa E712
                )
                .all()
            )

            count = len(expired_shares)
            for share in expired_shares:
                print(f"Deleting share {share.id} (expires_at: {share.expires_at})")
                db.delete(share)

            db.commit()
            print(f"Cleaned up {count} expired shares at {datetime.now()}")
            return {"status": "success", "deleted": count}
        except Exception as e:
            db.rollback()
            print(f"Error cleaning up expired shares: {e}")
            return {"status": "error", "message": str(e)}
        finally:
            db.close()

    def start(self):
        if self._scheduler is None:
            self._initialize()

        if not self._scheduler.running:
            self._scheduler.add_job(
                self.cleanup_expired_shares,
                trigger=CronTrigger(hour=settings.CRON_HOUR, minute=settings.CRON_MINUTE),
                id="cleanup_expired_shares",
                name="Clean up expired shares",
                replace_existing=True,
            )

            self._scheduler.start()
            print(
                f"Scheduler started at {datetime.now()}. "
                f"Next run at {self._scheduler.get_job('cleanup_expired_shares').next_run_time}"
            )

    def shutdown(self):
        if self._scheduler is not None and self._scheduler.running:
            self._scheduler.shutdown()
            print("Scheduler shut down")
            self._scheduler = None
