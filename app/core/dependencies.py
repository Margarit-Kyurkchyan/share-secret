from typing import Annotated, Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError, jwt
from jose.exceptions import JWKError

from app.core.config import Settings, get_settings, settings
from app.core.db import SessionDep
from app.core.enums import UserRole
from app.core.helpers import has_permission, has_role
from app.core.permissions import Permission
from app.core.utils import bearer_scheme, extract_rsa_key, get_jwks
from app.models import User
from app.services.auth import AuthService
from app.services.security import SecurityService
from app.services.shares import ShareService
from app.services.stats import StatsService
from app.services.telemetry import TelemetryService
from app.services.users import UserService
from app.tasks import CleanupScheduler


def check_ip_allowed(request: Request) -> None:
    real_ip = request.headers.get("cf-connecting-ip", request.client.host)
    if real_ip not in settings.TRUSTED_HOSTS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Access is denied.",
        )


async def check_ip_allowed_dependency(request: Request) -> None:
    check_ip_allowed(request)


def get_scheduler(request: Request) -> CleanupScheduler:
    scheduler: CleanupScheduler | None = getattr(request.app.state, "scheduler", None)
    if not scheduler:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Scheduler not initialized"
        )
    return scheduler


def get_security(request: Request) -> SecurityService:
    return request.app.state.security


def get_stats(request: Request) -> StatsService:
    return request.app.state.stats


def get_telemetry(request: Request) -> TelemetryService:
    return request.app.state.telemetry


def get_user_service(request: Request) -> UserService:
    return request.app.state.user_service


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_share_service(request: Request) -> ShareService:
    return request.app.state.share_service


async def verify_token(
    request: Request,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")

    token = credentials.credentials
    try:
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        if not kid:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing key ID")

        jwks = await get_jwks(settings)
        rsa_key = extract_rsa_key(jwks, kid)
        if not rsa_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Unable to find appropriate key"
            )

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=[settings.ALGORITHM],
            audience=settings.API_AUDIENCE,
            issuer=f"https://{settings.AUTH0_DOMAIN}/",
        )

        auth0_id = payload.get("sub")
        if not auth0_id or not str(auth0_id).startswith("auth0|"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth0 ID format")

        user_id = str(auth0_id).split("|", 1)[1]

        user_service = get_user_service(request)
        user = user_service.get_user_by_id(session, user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

        return user

    except (JWTError, JWKError) as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {e}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Unexpected error: {e}"
        )


def require_role(*allowed_roles: UserRole) -> Callable[..., Depends]:
    if not allowed_roles:
        raise RuntimeError("require_role() must be given at least one role")

    async def dependency(user: User = Depends(verify_token)) -> User:
        if not has_role(user, allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: insufficient role",
            )
        return user

    return dependency


def require_permissions(*perms: Permission) -> Callable[..., Depends]:
    if not perms:
        raise RuntimeError("require_permissions() must be given at least one permission")

    async def dependency(user: User = Depends(verify_token)) -> User:
        missing: list[Permission] = [p for p in perms if not has_permission(user, p)]
        if missing:
            missing_str = ", ".join(getattr(p, "value", str(p)) for p in missing)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Forbidden: missing permission(s): {missing_str}",
            )
        return user

    return dependency
