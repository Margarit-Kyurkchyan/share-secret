from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.db import SessionDep
from app.core.dependencies import get_auth_service, get_user_service, require_permissions
from app.core.permissions import Permission
from app.models.user import UserRole
from app.schemas.users import CountOut, DeleteOut, RoleUpdate, UserOut, UserUpdate
from app.services.auth import AuthService
from app.services.users import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=list[UserOut])
def list_users(
    session: SessionDep,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _: Any = Depends(require_permissions(Permission.USER_LIST)),
    users: UserService = Depends(get_user_service),
):
    return users.list_users(session, offset=offset, limit=limit)


@router.get("/count", response_model=CountOut)
def count_users(
    session: SessionDep,
    _: Any = Depends(require_permissions(Permission.USER_LIST)),
    users: UserService = Depends(get_user_service),
):
    return CountOut(count=users.count_users(session))


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: str,
    session: SessionDep,
    _: Any = Depends(require_permissions(Permission.USER_LIST)),
    users: UserService = Depends(get_user_service),
):
    user = users.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserUpdate,
    session: SessionDep,
    _: Any = Depends(require_permissions(Permission.USER_EDIT)),
    users: UserService = Depends(get_user_service),
):
    user = users.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    update_data = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    user = users.update_user(session, user, update_data)
    return user


@router.patch("/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: RoleUpdate,
    session: SessionDep,
    _: Any = Depends(require_permissions(Permission.ROLE_EDIT)),
    users: UserService = Depends(get_user_service),
):
    user = users.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.role == UserRole.ADMIN and payload.role != UserRole.ADMIN:
        if users.count_admins(session) <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot demote the last ADMIN"
            )

    user = users.set_role(session, user, payload.role)
    return user


@router.delete("/{user_id}", response_model=DeleteOut)
async def delete_user(
    user_id: str,
    session: SessionDep,
    _: Any = Depends(require_permissions(Permission.USER_DELETE)),
    users: UserService = Depends(get_user_service),
    auth_service: AuthService = Depends(get_auth_service),
):
    user = users.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.role == UserRole.ADMIN and users.count_admins(session) <= 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete the last ADMIN")

    if user.id:
        try:
            await auth_service.delete_user(user.id)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Auth0 delete failed: {e}")

    users.delete_user(session, user)
    return DeleteOut(ok=True, deleted=1)
