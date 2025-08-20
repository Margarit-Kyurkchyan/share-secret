import hashlib
import ipaddress
import uuid
from typing import Iterable, Optional

from fastapi import Request
from sqlalchemy.orm import Session
from ua_parser import user_agent_parser

from app.core.enums import SecretAction, SecretEventReason
from app.models import SecretEvent


class TelemetryService:
    _BOT_TOKENS = ("bot", "spider", "crawl", "preview", "scanner")

    def __init__(
        self,
        *,
        ip_salt: str,
        trusted_proxy_cidrs: Optional[Iterable[str]] = None,
        max_ua_len: int = 1024,
        sample_rate: float = 1.0,
        ignore_bots: bool = False,
    ):
        self._salt = ip_salt or ""
        self._trusted_proxies = self._compile_cidrs(trusted_proxy_cidrs or [])
        self._max_ua_len = max(128, min(int(max_ua_len), 8192))
        self._sample_rate = float(sample_rate)
        self._ignore_bots = bool(ignore_bots)

    def log_event(
        self,
        request: Request,
        session: Session,
        *,
        action: SecretAction,
        secret_id: Optional[str],
        success: bool,
        reason: SecretEventReason = SecretEventReason.NONE,
        commit: bool = True,
    ) -> None:
        if self._sample_rate < 1.0:
            if (uuid.uuid4().int % 10_000) / 10_000 > self._sample_rate:
                return

        ip = self._extract_client_ip(request) or "0.0.0.0"

        ua_raw = (request.headers.get("user-agent") or "").strip()
        if self._ignore_bots and self._looks_like_bot(ua_raw):
            return

        ua_raw_capped = ua_raw[: self._max_ua_len]
        parsed = self._parse_ua_safe(ua_raw_capped)

        event = SecretEvent(
            id=str(uuid.uuid4()),
            secret_id=secret_id,
            action=action,
            ip_hash=self._hash_ip(ip),
            ip_prefix=self._bucket(ip),
            ua_raw=ua_raw_capped,
            ua_browser=parsed.get("browser"),
            ua_os=parsed.get("os"),
            ua_device=parsed.get("device"),
            success=success,
            reason=reason,
        )

        try:
            session.add(event)
            if commit:
                session.commit()
            else:
                session.flush()
        except Exception:
            session.rollback()
            return

    @staticmethod
    def _compile_cidrs(cidrs: Iterable[str]) -> list[ipaddress._BaseNetwork]:
        nets = []
        for c in cidrs:
            c = (c or "").strip()
            if not c:
                continue
            try:
                nets.append(ipaddress.ip_network(c, strict=False))
            except Exception:
                pass
        return nets

    def _extract_client_ip(self, request: Request) -> Optional[str]:
        peer = (request.client.host if request.client else None) or ""
        peer_ip = self._valid_ip_or_none(peer)

        if not self._trusted_proxies:
            return peer_ip

        if peer_ip and self._ip_in_trusted(peer_ip):
            fwd = request.headers.get("x-forwarded-for") or ""
            for part in (p.strip() for p in fwd.split(",") if p.strip()):
                ip = self._valid_ip_or_none(part)
                if ip:
                    return ip
            xr = request.headers.get("x-real-ip")
            ip = self._valid_ip_or_none(xr)
            if ip:
                return ip

        return peer_ip

    @staticmethod
    def _valid_ip_or_none(value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        try:
            ipaddress.ip_address(value)
            return value
        except Exception:
            return None

    def _ip_in_trusted(self, ip: str) -> bool:
        try:
            addr = ipaddress.ip_address(ip)
            return any(addr in net for net in self._trusted_proxies)
        except Exception:
            return False

    def _hash_ip(self, ip: str) -> str:
        return hashlib.sha256((self._salt + ip).encode("utf-8")).hexdigest()

    @staticmethod
    def _bucket(ip: str) -> str:
        try:
            if ":" in ip:
                net = ipaddress.ip_network(f"{ip}/64", strict=False)
            else:
                net = ipaddress.ip_network(f"{ip}/24", strict=False)
            return str(net)
        except Exception:
            return "unknown"

    @staticmethod
    def _parse_ua_safe(ua_raw: str) -> dict[str, str]:
        try:
            parsed = user_agent_parser.Parse(ua_raw or "")
        except Exception:
            parsed = {}

        ua = parsed.get("user_agent") or {}
        os_ = parsed.get("os") or {}
        dev = parsed.get("device") or {}

        def norm(v: Optional[str]) -> str:
            v = (v or "").strip()
            return v or "Unknown"

        return {
            "browser": norm(ua.get("family")),
            "os": norm(os_.get("family")),
            "device": norm(dev.get("family")),
        }

    def _looks_like_bot(self, ua_raw: str) -> bool:
        u = (ua_raw or "").lower()
        return any(tok in u for tok in self._BOT_TOKENS)
