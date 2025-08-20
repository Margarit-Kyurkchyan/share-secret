from fastapi import APIRouter, Depends

from app.api.routes import auth, stats
from app.api.routes.base import router as pages_router
from app.api.routes.shares import router as shares_router
from app.api.routes.users import router as users_router
from app.core.dependencies import check_ip_allowed_dependency


def build_api_router() -> APIRouter:
    deps = [Depends(check_ip_allowed_dependency)]
    router = APIRouter()
    router.include_router(users_router, dependencies=deps)
    router.include_router(auth.router, dependencies=deps)
    router.include_router(stats.router, dependencies=deps)
    router.include_router(shares_router, dependencies=deps)
    router.include_router(pages_router, dependencies=deps)
    return router
