from typing import Any

from pydantic import EmailStr
from sqlalchemy import func

from app.core.db import SessionDep
from app.core.enums import UserRole
from app.models import User


class UserService:
    @staticmethod
    def get_user_by_id(session: SessionDep, user_id: str) -> User | None:
        return session.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_user_by_email(session: SessionDep, user_email: EmailStr) -> User | None:
        return session.query(User).filter(User.email == user_email).first()

    @staticmethod
    def list_users(session: SessionDep, offset: int = 0, limit: int = 100) -> list[User]:
        return (
            session.query(User).order_by(User.created_at.desc().nullslast()).offset(offset).limit(limit).all()
        )

    @staticmethod
    def count_users(session: SessionDep) -> int:
        return session.query(func.count(User.id)).scalar() or 0

    @staticmethod
    def count_admins(session: SessionDep) -> int:
        return session.query(func.count(User.id)).filter(User.role == UserRole.ADMIN).scalar() or 0

    @staticmethod
    def create_user(session: SessionDep, user_data: dict[str, Any]) -> User:
        db_user = User(**user_data)
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
        return db_user

    @staticmethod
    def update_user(session: SessionDep, user: User, update_data: dict[str, Any]) -> User:
        for field, value in update_data.items():
            if hasattr(user, field):
                setattr(user, field, value)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    @staticmethod
    def set_role(session: SessionDep, user: User, role: UserRole) -> User:
        user.role = role
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    @staticmethod
    def delete_user(session: SessionDep, user: User) -> None:
        session.delete(user)
        session.commit()

    @staticmethod
    def prepare_user_data(payload: Any) -> dict[str, Any]:
        return {
            "id": payload.id,
            "email": payload.email,
        }
