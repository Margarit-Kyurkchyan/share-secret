import tempfile
import uuid
from datetime import timedelta

from fastapi import HTTPException, Request, UploadFile, status
from starlette.responses import FileResponse

from app.core.db import SessionDep
from app.core.enums import SecretAction, SecretEventReason
from app.core.utils import is_share_accessible, now_utc, should_delete_after_view
from app.models.share import Share
from app.schemas.share import ShareResponse, ShareViewResponse
from app.services.security import SecurityService
from app.services.telemetry import TelemetryService


class ShareService:
    def __init__(self, security_service: SecurityService) -> None:
        self._security_service = security_service

    async def create_share(
        self,
        session: SessionDep,
        content_type: str,
        text_content: str | None,
        file: UploadFile | None,
        max_views: int,
        expires_in: int,
        password: str | None,
        telemetry: TelemetryService,
        request: Request,
    ) -> ShareResponse:
        share_id = str(uuid.uuid4())
        expires_at = now_utc() + timedelta(seconds=expires_in) if expires_in != -1 else None
        password_hash = self._security_service.hash_password(password.strip()) if password else None

        share = Share(
            id=share_id,
            content_type=content_type,
            max_views=max_views if max_views != -1 else -1,
            expires_at=expires_at,
            password_hash=password_hash,
        )

        if content_type == "text":
            if not text_content or not text_content.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Text content is required"
                )
            share.text_content = text_content.strip()

        elif content_type == "file":
            if not file:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is required")

            # Read file content
            file_content = await file.read()

            # Check file size against MAX_FILE_SIZE
            from app.core.config import settings

            if len(file_content) > settings.MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File size exceeds the maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB",
                )

            share.file_content = file_content
            share.file_name = file.filename
            share.file_mime_type = file.content_type
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid content type")

        session.add(share)
        session.commit()

        telemetry.log_event(
            request=request,
            session=session,
            action=SecretAction.GENERATE,
            secret_id=share_id,
            success=True,
        )

        return ShareResponse(share_id=share_id, expires_at=expires_at, max_views=max_views)

    @staticmethod
    async def view_share(
        session: SessionDep,
        share_id: str,
        telemetry: TelemetryService,
        request: Request,
    ) -> ShareViewResponse:
        share: Share | None = session.query(Share).filter(Share.id == share_id).first()

        is_accessible, reason = is_share_accessible(share)
        if not is_accessible:
            telemetry.log_event(
                request=request,
                session=session,
                action=SecretAction.OPEN,
                secret_id=share_id,
                success=False,
                reason=reason,
            )
            error_messages = {
                "not_found": "Share not found or has been deleted",
                "expired": "This share has expired",
                "max_views": "The maximum number of views has been reached",
            }
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_messages.get(reason, "Share not available"),
            )

        if share.password_hash is not None:
            return ShareViewResponse(
                needs_password=True,
                content_type=share.content_type,
                expires_at=share.expires_at,
                current_views=share.current_views,
                max_views=share.max_views,
            )

        will_be_deleted = should_delete_after_view(share, increment_views=True)
        share.current_views += 1
        session.commit()

        telemetry.log_event(
            request=request,
            session=session,
            action=SecretAction.OPEN,
            secret_id=share.id,
            success=True,
        )

        return ShareViewResponse(
            needs_password=False,
            content_type=share.content_type,
            content=share.text_content if share.content_type == "text" else None,
            file_name=share.file_name if share.content_type == "file" else None,
            file_mime_type=share.file_mime_type if share.content_type == "file" else None,
            expires_at=share.expires_at,
            current_views=share.current_views,
            max_views=share.max_views,
            will_be_deleted=will_be_deleted,
        )

    async def verify_password_and_view(
        self,
        session: SessionDep,
        share_id: str,
        password: str,
        telemetry: TelemetryService,
        request: Request,
    ) -> ShareViewResponse:
        share: Share | None = session.query(Share).filter(Share.id == share_id).first()

        if not share or share.password_hash is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="This share is not password protected"
            )

        if not self._security_service.verify_password(password, share.password_hash):
            telemetry.log_event(
                action=SecretAction.OPEN,
                secret_id=share.id,
                session=session,
                request=request,
                success=False,
                reason=SecretEventReason.WRONG_PASSWORD,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect password. Please try again."
            )

        will_be_deleted = should_delete_after_view(share, increment_views=True)
        share.current_views += 1
        session.commit()

        telemetry.log_event(
            action=SecretAction.OPEN,
            secret_id=share.id,
            request=request,
            session=session,
            success=True,
        )

        return ShareViewResponse(
            needs_password=False,
            content_type=share.content_type,
            content=share.text_content if share.content_type == "text" else None,
            file_name=share.file_name if share.content_type == "file" else None,
            file_mime_type=share.file_mime_type if share.content_type == "file" else None,
            expires_at=share.expires_at,
            current_views=share.current_views,
            max_views=share.max_views,
            will_be_deleted=will_be_deleted,
        )

    @staticmethod
    async def download_file(session: SessionDep, share_id: str) -> FileResponse:
        share: Share | None = session.query(Share).filter(Share.id == share_id).first()

        if not share or not share.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

        if share.content_type != "file":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="This share does not contain a file"
            )

        temp_file = tempfile.NamedTemporaryFile(delete=False)
        temp_file.write(share.file_content)
        temp_file.close()

        return FileResponse(
            temp_file.name,
            filename=share.file_name,
            media_type=share.file_mime_type or "application/octet-stream",
        )
