import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import build_api_router
from app.core.config import settings
from app.core.errors import wire_error_handlers
from app.core.middleware import wire_middlewares
from app.core.services import lifespan

os.makedirs("app/static", exist_ok=True)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description=settings.APP_DESCRIPTION,
        version="1.0.0",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    wire_middlewares(app)
    wire_error_handlers(app)

    app.include_router(build_api_router())

    app.mount(
        "/static",
        StaticFiles(directory="app/static", html=False, check_dir=True, follow_symlink=False),
        name="static",
    )
    return app


app = create_app()
