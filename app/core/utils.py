from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPBearer

from app.cache.jwk_cache import cache as jwk_cache
from app.core.config import Settings, get_settings
from app.core.enums import SecretEventReason, SecretStatus
from app.models.share import Share

bearer_scheme = HTTPBearer()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def is_share_expired(share: Share) -> bool:
    if share.expires_at and now_utc() > share.expires_at:
        return True
    return False


def is_share_view_limit_reached(share: Share) -> bool:
    return share.max_views != -1 and share.current_views >= share.max_views


def is_share_accessible(share: Share) -> tuple[bool, SecretEventReason | None]:
    if not share or not share.is_active:
        return False, SecretEventReason.NOT_FOUND

    if is_share_expired(share):
        return False, SecretEventReason.EXPIRED

    if is_share_view_limit_reached(share):
        return False, SecretEventReason.MAX_VIEWS

    return True, None


def should_delete_after_view(share: Share, increment_views: bool = True) -> bool:
    if not increment_views:
        return False

    if share.max_views != -1:
        return (share.current_views + 1) >= share.max_views

    return False


async def get_jwks(
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, Any]:
    return await jwk_cache.get_jwks(settings.AUTH0_DOMAIN)


def extract_rsa_key(jwks: dict[str, Any], kid: str) -> dict[str, str]:
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return {
                "kty": key["kty"],
                "kid": key["kid"],
                "use": key["use"],
                "n": key["n"],
                "e": key["e"],
            }
    return {}


def base_url_from_domain(domain: str) -> str:
    d = domain.strip().rstrip("/")
    if d.startswith("http://") or d.startswith("https://"):
        return d
    return f"https://{d}"


def is_expired_row(s: Share, now: datetime) -> bool:
    views_cap_reached = s.max_views is not None and s.max_views != -1 and s.current_views >= s.max_views
    time_expired = s.expires_at is not None and s.expires_at <= now
    return bool(views_cap_reached or time_expired)


def status_of_row(s: Share, now: datetime) -> SecretStatus:
    if is_expired_row(s, now):
        return SecretStatus.EXPIRED
    return SecretStatus.OPENED if (s.current_views or 0) > 0 else SecretStatus.ACTIVE


def ttl_seconds(s: Share, now: datetime) -> int | None:
    if s.expires_at is None:
        return None
    remaining = int((s.expires_at - now).total_seconds())
    return max(0, remaining)
