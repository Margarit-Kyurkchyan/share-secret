from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.db import SessionDep
from app.core.dependencies import get_scheduler, get_share_service, get_telemetry, require_permissions
from app.core.permissions import Permission
from app.schemas.share import ShareResponse, ShareViewResponse
from app.services.shares import ShareService
from app.services.telemetry import TelemetryService
from app.tasks import CleanupScheduler

router = APIRouter(tags=["secrets"])


@router.post("/create", response_model=ShareResponse)
async def create_share(
    session: SessionDep,
    request: Request,
    telemetry: TelemetryService = Depends(get_telemetry),
    content_type: str = Form(...),
    text_content: str | None = Form(None),
    file: UploadFile | None = File(None),
    max_views: int = Form(1),
    expires_in: int = Form(settings.DEFAULT_EXPIRES_IN),
    password: str | None = Form(None),
    share_service: ShareService = Depends(get_share_service),
) -> ShareResponse:
    return await share_service.create_share(
        session, content_type, text_content, file, max_views, expires_in, password, telemetry, request
    )


@router.get("/share/{share_id}", response_model=ShareViewResponse)
async def view_share(
    session: SessionDep,
    request: Request,
    share_id: str,
    telemetry: TelemetryService = Depends(get_telemetry),
    share_service: ShareService = Depends(get_share_service),
) -> ShareViewResponse:
    return await share_service.view_share(session, share_id, telemetry, request)


@router.post("/share/{share_id}", response_model=ShareViewResponse)
async def verify_password_and_view(
    session: SessionDep,
    request: Request,
    share_id: str,
    password: str = Form(...),
    telemetry: TelemetryService = Depends(get_telemetry),
    share_service: ShareService = Depends(get_share_service),
) -> ShareViewResponse:
    return await share_service.verify_password_and_view(session, share_id, password, telemetry, request)


@router.get("/download/{share_id}", response_class=FileResponse)
async def download_file(
    session: SessionDep,
    share_id: str,
    share_service: ShareService = Depends(get_share_service),
) -> FileResponse:
    return await share_service.download_file(session, share_id)


@router.get("/cleanup")
async def cleanup_expired_shares_endpoint(
    scheduler: CleanupScheduler = Depends(get_scheduler),
    _: object = Depends(require_permissions(Permission.SECRET_CLEANUP)),
):
    return await scheduler.cleanup_expired_shares()
