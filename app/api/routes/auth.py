from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.db import SessionDep
from app.core.dependencies import get_auth_service, get_user_service
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.users import UserCreate
from app.services.auth import AuthService
from app.services.users import UserService

router = APIRouter(prefix="/admin/auth", tags=["authentication"])


@router.post("/register")
async def register_user(
    session: SessionDep,
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
    user_service: UserService = Depends(get_user_service),
) -> dict[str, Any]:
    try:
        auth_response = await auth_service.register_user(payload.model_dump())
        user_data = user_service.prepare_user_data(
            UserCreate(**payload.model_dump(), id=auth_response.get("_id"))
        )
        user_service.create_user(session, user_data)
        return auth_response
    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create user: {str(e)}"
        )


@router.post("/login")
async def login_user(
    session: SessionDep,
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
    user_service: UserService = Depends(get_user_service),
) -> dict[str, Any]:
    try:
        user = user_service.get_user_by_email(session, payload.email)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return await auth_service.login_user(payload.model_dump())
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to authenticate: {str(e)}"
        )
