"""Agenda : flux iCalendar (RFC 5545) des séances, lu par l'application Calendrier avec un lien privé révocable.

Le lien ne donne accès qu'aux titres, dates et durées. Le jeton est aléatoire (256 bits), montré une fois ; la base n'en garde que l'empreinte.
"""
from __future__ import annotations

import hashlib
import logging
import re
import secrets
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response

from app import i18n
from app.coach.reminders import start_of
from app.repo import Repo

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
PAST_DAYS = 60


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _text(v: str) -> str:
    return v.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def _fold(line: str) -> str:
    """Lignes de 75 octets au plus, sans couper un caractère UTF-8."""
    out, size = "", 0
    for ch in line:
        n = len(ch.encode())
        if size + n > 74:
            out, size = out + "\r\n ", 1
        out, size = out + ch, size + n
    return out


def build_ics(rows: list[dict[str, Any]], prefs: dict[str, Any], now: datetime) -> str:
    stamp = "%Y%m%dT%H%M%SZ"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//COACH//Sport Coach//FR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Coach",
             "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    for r in rows:
        if r["status"] == "skipped":
            continue
        d = r["details"] or {}
        at = start_of(r, prefs).astimezone(UTC)
        mark = "✓ " if r["status"] == "done" else i18n.tr("Bonus") + " : " if d.get("optional") else ""
        lines += ["BEGIN:VEVENT", f"UID:session-{r['id']}@coach", f"DTSTAMP:{now.astimezone(UTC).strftime(stamp)}", f"DTSTART:{at.strftime(stamp)}",
                  f"DTEND:{(at + timedelta(minutes=r['duration_min'])).strftime(stamp)}", f"SUMMARY:{_text(mark + i18n.tr(r['title']))}", "END:VEVENT"]
    return "\r\n".join(_fold(x) for x in [*lines, "END:VCALENDAR"]) + "\r\n"


class RedactToken(logging.Filter):
    """Le jeton est dans l'adresse : il ne doit pas finir dans le journal d'accès."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(re.sub(r"/calendar/[^/?\s]+", "/calendar/***", a) if isinstance(a, str) else a for a in record.args)
        return True


def build_router(get_repo: Any) -> APIRouter:
    router = APIRouter(tags=["calendar"])

    @router.get("/calendar/{token}.ics")
    def feed(token: str, repo: Repo = Depends(get_repo)) -> Response:
        user_id = repo.find_calendar_user(token_hash(token)) if TOKEN_RE.match(token) else None
        if user_id is None:
            raise HTTPException(404, "Agenda inconnu.")
        with i18n.use(repo.get_language(user_id)):
            body = build_ics(repo.list_sessions(user_id, date.today() - timedelta(days=PAST_DAYS), None), repo.get_prefs(user_id), datetime.now(UTC))
        return Response(body, media_type="text/calendar; charset=utf-8", headers={"Cache-Control": "private, no-store"})

    return router
