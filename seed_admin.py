import asyncio
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User
from app.models.user import UserRole
from app.services.auth import AuthService

if not settings.DATABASE_URL:
    print("❌ DATABASE_URL is not set")
    sys.exit(1)

engine = create_engine(settings.DATABASE_URL, future=True)


def register_user_sync(email: str, password: str) -> dict:
    async def _run():
        svc = AuthService()
        return await svc.register_user({"email": email, "password": password})

    return asyncio.run(_run())


def seed_admin():
    with Session(engine) as session:
        # 0) Already present?
        user = session.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if user:
            print(f"✅ Admin user already exists: {user.email}")
            return

        print("➡️  Creating initial admin…")

        # 1) Create in auth backend (awaited)
        try:
            auth_response = register_user_sync(settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD)
        except Exception as e:
            print(f"⚠️ AuthService.register_user failed: {e}")
            sys.exit(1)

        uid = (auth_response or {}).get("_id") or getattr(settings, "ADMIN_ID", "seed-admin-1")

        # 2) Insert into app DB
        new_user = User(
            id=uid,
            email=settings.ADMIN_EMAIL,
            is_active=True,
            role=UserRole.ADMIN.value,
        )
        session.add(new_user)
        session.commit()

        print(f"🎉 Admin seeded: {settings.ADMIN_EMAIL} (role=ADMIN)")


if __name__ == "__main__":
    seed_admin()
