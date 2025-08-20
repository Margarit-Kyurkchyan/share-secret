import logging
import traceback
from typing import Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import settings


def _payload(status_code: int, *, error: str, message: str, details: Optional[object] = None):
    return {
        "error": error,
        "message": message or error,
        "status_code": status_code,
        "details": details,
    }


def wire_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def on_exception(request: Request, exc: Exception):
        logging.exception("Unhandled exception")
        details = None
        if settings.DEBUG:
            details = {
                "type": exc.__class__.__name__,
                "error": str(exc),
                "traceback": traceback.format_exc().splitlines()[-20:],
            }
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal Server Error",
                "message": "An unexpected error occurred. Please try again later.",
                "status_code": 500,
                "details": details,
            },
        )

    @app.exception_handler(HTTPException)
    async def on_http_exception(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=_payload(
                exc.status_code,
                error="HTTP Error",
                message=str(getattr(exc, "detail", exc)),
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_payload(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                error="Validation Error",
                message="Invalid request data",
                details=exc.errors(),
            ),
        )
