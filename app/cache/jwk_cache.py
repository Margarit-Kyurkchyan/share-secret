import asyncio
from datetime import datetime, timedelta
from typing import Any

import httpx
from fastapi import HTTPException, status


class JWKSCache:
    def __init__(self, cache_duration: int = 3600):
        self.cache_duration = cache_duration
        self.jwks: dict[str, Any] | None = None
        self.cached_at: datetime | None = None
        self._lock = asyncio.Lock()

    async def get_jwks(self, domain: str) -> dict[str, Any]:
        async with self._lock:
            now = datetime.now()

            if (
                self.jwks is not None
                and self.cached_at is not None
                and now - self.cached_at < timedelta(seconds=self.cache_duration)
            ):
                return self.jwks

            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(f"https://{domain}/.well-known/jwks.json")
                    response.raise_for_status()

                    self.jwks = response.json()
                    self.cached_at = now
                    return self.jwks

            except httpx.RequestError as e:
                if self.jwks is not None:
                    return self.jwks
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Auth service unavailable: {str(e)}",
                )
            except httpx.HTTPStatusError as e:
                if self.jwks is not None:
                    return self.jwks
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Auth service error: {e.response.status_code}",
                )


cache = JWKSCache()
