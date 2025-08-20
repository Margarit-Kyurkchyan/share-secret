from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import settings


def wire_middlewares(app: FastAPI) -> None:
    trusted_hosts = [h.strip() for h in (settings.TRUSTED_HOSTS or []) if h.strip()]
    if not trusted_hosts and settings.DEBUG:
        trusted_hosts = ["localhost", "127.0.0.1", "::1"]
    if trusted_hosts:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=trusted_hosts)

    app.add_middleware(GZipMiddleware, minimum_size=1024)

    allow_origins = settings.CORS_ORIGINS or []
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
