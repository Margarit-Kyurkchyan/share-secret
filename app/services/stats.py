import datetime

from sqlalchemy import and_, func, or_

from app.core.db import SessionDep
from app.core.enums import SecretAction, SecretStatus, SortBy, SortDir
from app.core.utils import now_utc, status_of_row, ttl_seconds
from app.models import SecretEvent, Share
from app.schemas.stats import LiveEvent, SecretListItem, SecretListResponse, StatsSummary


class StatsService:
    @staticmethod
    def summary(session: SessionDep) -> StatsSummary:
        now = now_utc()
        dayago = now - datetime.timedelta(days=1)
        q = session.query

        total_gen = q(SecretEvent).filter(SecretEvent.action == SecretAction.GENERATE).count()
        total_open = q(SecretEvent).filter(SecretEvent.action == SecretAction.OPEN).count()

        today_gen = (
            q(SecretEvent)
            .filter(SecretEvent.action == SecretAction.GENERATE, SecretEvent.ts >= dayago)
            .count()
        )
        today_open = (
            q(SecretEvent).filter(SecretEvent.action == SecretAction.OPEN, SecretEvent.ts >= dayago).count()
        )

        top_browsers = dict(
            session.query(SecretEvent.ua_browser, func.count())
            .group_by(SecretEvent.ua_browser)
            .order_by(func.count().desc())
            .limit(5)
            .all()
        )

        return StatsSummary(
            total_gen=total_gen,
            total_open=total_open,
            today_gen=today_gen,
            today_open=today_open,
            top_browsers=top_browsers,
        )

    @staticmethod
    def recent_events(session: SessionDep, limit: int = 20) -> list[LiveEvent]:
        rows: list[SecretEvent] = (
            session.query(SecretEvent)
            .order_by(SecretEvent.ts.desc(), SecretEvent.id.desc())
            .limit(limit)
            .all()
        )
        return [
            LiveEvent(
                id=r.id,
                ts=r.ts,
                ip=r.ip_prefix,
                action=r.action.value if hasattr(r.action, "value") else str(r.action),
                ua_browser=r.ua_browser,
                ua_os=r.ua_os,
                ua_device=r.ua_device,
                success=bool(r.success),
                reason=(
                    r.reason.value if hasattr(r.reason, "value") else (str(r.reason) if r.reason else None)
                ),
            )
            for r in rows
        ]

    @staticmethod
    def list_secrets(
        session: SessionDep,
        *,
        status: SecretStatus | None = None,
        sort_by: SortBy,
        sort_dir: SortDir,
        limit: int,
        offset: int,
    ) -> SecretListResponse:
        now = now_utc()
        q = session.query(Share)

        not_expired = or_(Share.expires_at.is_(None), Share.expires_at > now)
        under_view_cap = or_(
            Share.max_views.is_(None), Share.max_views == -1, Share.current_views < Share.max_views
        )

        if status == SecretStatus.EXPIRED:
            q = q.filter(
                or_(
                    and_(Share.expires_at.isnot(None), Share.expires_at <= now),
                    and_(
                        Share.max_views.isnot(None),
                        Share.max_views != -1,
                        Share.current_views >= Share.max_views,
                    ),
                )
            )
        elif status == SecretStatus.ACTIVE:
            q = q.filter(
                not_expired,
                under_view_cap,
                or_(Share.current_views.is_(None), Share.current_views == 0),
            )
        elif status == SecretStatus.OPENED:
            q = q.filter(
                not_expired,
                under_view_cap,
                func.coalesce(Share.current_views, 0) > 0,
            )

        total_count = q.count()

        if sort_by == SortBy.CREATED:
            sort_col = Share.created_at
        elif sort_by == SortBy.EXPIRES:
            sort_col = Share.expires_at
        else:
            sort_col = Share.current_views  # views

        order = (sort_col.asc() if sort_dir == SortDir.ASC else sort_col.desc()).nulls_last()

        rows: list[Share] = q.order_by(order).limit(limit).offset(offset).all()

        items: list[SecretListItem] = [
            SecretListItem(
                id=s.id,
                content_type=s.content_type,
                created_at=(s.created_at or now),
                expires_at=(s.expires_at or None),
                has_password=bool(s.password_hash),
                status=status_of_row(s, now),
                views=int(s.current_views or 0),
                max_views=int(s.max_views if (s.max_views is not None) else -1),
                ttl=ttl_seconds(s, now),
            )
            for s in rows
        ]

        return SecretListResponse(
            items=items,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_dir=sort_dir,
            status=status,
            count=total_count,
        )
