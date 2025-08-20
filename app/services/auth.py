import base64
import json
import time
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.core.utils import base_url_from_domain


class AuthService:
    _mgmt_token: str | None = None
    _mgmt_token_exp: float = 0.0

    @staticmethod
    async def register_user(payload: dict[str, Any]) -> dict[str, Any]:
        base_url = base_url_from_domain(settings.AUTH0_DOMAIN)
        body = {
            "client_id": settings.CLIENT_ID,
            "email": payload["email"],
            "password": payload["password"],
            "connection": settings.REALM,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(
                    f"{base_url}/dbconnections/signup",
                    headers={"content-type": "application/json"},
                    json=body,
                )
                r.raise_for_status()
                return r.json()
        except httpx.RequestError as e:
            raise HTTPException(503, f"Auth service unavailable: {e}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(e.response.status_code, e.response.text)

    @staticmethod
    async def login_user(payload: dict[str, Any]) -> dict[str, Any]:
        base_url = base_url_from_domain(settings.AUTH0_DOMAIN)
        body = {
            "grant_type": "http://auth0.com/oauth/grant-type/password-realm",
            "username": payload["email"],
            "password": payload["password"],
            "realm": settings.REALM,
            "scope": "openid profile email",
            "client_id": settings.CLIENT_ID,
            "client_secret": settings.CLIENT_SECRET,
        }
        if getattr(settings, "API_AUDIENCE", None):
            body["audience"] = settings.API_AUDIENCE

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(
                    f"{base_url}/oauth/token",
                    headers={"content-type": "application/json"},
                    json=body,
                )
                if r.status_code != 200:
                    try:
                        detail = r.json()
                    except Exception:
                        detail = r.text
                    raise HTTPException(r.status_code, detail)
                return r.json()
        except httpx.RequestError as e:
            raise HTTPException(503, f"Auth service unavailable: {e}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(e.response.status_code, e.response.text)

    @staticmethod
    def _mgmt_settings() -> dict[str, Any]:
        domain = settings.AUTH0_DOMAIN.strip()
        audience = (getattr(settings, "AUTH0_AUDIENCE", "") or f"https://{domain}/api/v2/").strip()

        client_id = getattr(settings, "MGMT_CLIENT_ID", None)
        client_secret = getattr(settings, "MGMT_CLIENT_SECRET", None)
        if not client_id or not client_secret:
            raise HTTPException(
                500,
                "MGMT_CLIENT_ID/MGMT_CLIENT_SECRET not set. "
                "Use a Machine-to-Machine app authorized for the Auth0 Management API.",
            )
        if "/api/v2" not in audience:
            raise HTTPException(
                500, f"AUTH0_AUDIENCE must point to the Management API, e.g. https://{domain}/api/v2/."
            )

        return {
            "domain": domain,
            "audience": audience if audience.endswith("/") else audience + "/",
            "client_id": client_id.strip(),
            "client_secret": client_secret.strip(),
            "timeout": 15.0,
        }

    @classmethod
    async def _get_m2m_token(cls) -> str:
        now = time.time()
        if cls._mgmt_token and (cls._mgmt_token_exp - 30) > now:
            return cls._mgmt_token

        s = cls._mgmt_settings()
        token_url = f"https://{s['domain']}/oauth/token"
        try:
            async with httpx.AsyncClient(timeout=s["timeout"]) as client:
                resp = await client.post(
                    token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": s["client_id"],
                        "client_secret": s["client_secret"],
                        "audience": s["audience"],
                    },
                    headers={"content-type": "application/x-www-form-urlencoded"},
                )
                resp.raise_for_status()
                data = resp.json()
                cls._mgmt_token = data["access_token"]
                cls._mgmt_token_exp = now + float(data.get("expires_in", 84000))
                return cls._mgmt_token
        except httpx.RequestError as e:
            raise HTTPException(503, f"Auth0 token error: {e}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                e.response.status_code, f"Failed to obtain Management API token: {e.response.text}"
            )

    @classmethod
    async def delete_user(cls, auth0_user_id: str) -> None:
        s = cls._mgmt_settings()
        token = await cls._get_m2m_token()
        encoded_id = quote(f"auth0|{auth0_user_id}", safe="")
        url = f"https://{s['domain']}/api/v2/users/{encoded_id}"
        try:
            async with httpx.AsyncClient(timeout=s["timeout"]) as client:
                resp = await client.delete(url, headers={"Authorization": f"Bearer {token}"})
                if resp.status_code in (200, 204, 404):
                    return
                if resp.status_code == 403:
                    try:
                        parts = token.split(".")
                        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "===").decode())
                        aud = payload.get("aud")
                        scope = payload.get("scope")
                        msg = (
                            f"403 from Management API. Token aud={aud}, scope={scope} — require delete:users."
                        )
                    except Exception:
                        msg = (
                            "403 from Management API. Ensure client grant includes "
                            "delete:users and audience is /api/v2/."
                        )
                    raise HTTPException(403, msg)
                try:
                    detail = resp.json()
                except Exception:
                    detail = resp.text
                raise HTTPException(resp.status_code, detail)
        except httpx.RequestError as e:
            raise HTTPException(503, f"Auth0 delete error: {e}")

    @classmethod
    async def find_auth0_user_by_email(cls, email: str) -> list[dict[str, Any]]:
        s = cls._mgmt_settings()
        token = await cls._get_m2m_token()
        url = f"https://{s['domain']}/api/v2/users-by-email"
        try:
            async with httpx.AsyncClient(timeout=s["timeout"]) as client:
                r = await client.get(
                    url, params={"email": email}, headers={"Authorization": f"Bearer {token}"}
                )
                r.raise_for_status()
                data = r.json()
                return data if isinstance(data, list) else []
        except httpx.RequestError as e:
            raise HTTPException(503, f"Auth0 lookup error: {e}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(e.response.status_code, e.response.text)
