import asyncio
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.core.db import SessionDep
from app.core.dependencies import get_stats, require_role, verify_token
from app.core.enums import SecretStatus, SortBy, SortDir, UserRole
from app.core.utils import now_utc
from app.models import User
from app.schemas.stats import LiveEventsPayload, SecretListResponse, StatsSummary
from app.services.stats import StatsService

router = APIRouter(prefix="/admin/stats", tags=["admin"])


@router.get("/summary", response_model=StatsSummary)
async def stats_summary(
    session: SessionDep,
    stats: StatsService = Depends(get_stats),
    _: object = Depends(require_role(UserRole.ADMIN, UserRole.MODERATOR)),
) -> StatsSummary:
    return stats.summary(session)


@router.get("/live")
async def stats_live(
    session: SessionDep,
    limit: int = Query(20, ge=1, le=200),
    stats: StatsService = Depends(get_stats),
    _: object = Depends(require_role(UserRole.ADMIN, UserRole.MODERATOR)),
) -> StreamingResponse:
    async def eventgen() -> AsyncGenerator[str, None]:
        while True:
            recent = stats.recent_events(session, limit=limit)
            payload = LiveEventsPayload(
                recent=recent,
                t=now_utc(),
            )
            yield "data: " + payload.model_dump_json() + "\n\n"
            await asyncio.sleep(3)

    return StreamingResponse(eventgen(), media_type="text/event-stream")


@router.get("/secrets", response_model=SecretListResponse)
def list_secrets(
    session: SessionDep,
    status: SecretStatus | None = Query(None),
    sort_by: SortBy = Query(SortBy.CREATED),
    sort_dir: SortDir = Query(SortDir.DESC),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    _: User = Depends(verify_token),
    stats: StatsService = Depends(get_stats),
) -> SecretListResponse:
    return stats.list_secrets(
        session,
        status=status,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )
