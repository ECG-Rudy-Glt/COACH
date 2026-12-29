"""Rappels de séance : une notification avant l'heure prévue, réglable par jour de la semaine. Déterministe, sans LLM.

Rien ne part si la séance est faite, passée ou s'il n'y en a pas. Une seule notification par horaire : les séances d'un même créneau sont regroupées.
"""
from __future__ import annotations

import logging
import os
import re
import threading
import time as clock
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app import i18n
from app.coach import notify
from app.repo import Repo

log = logging.getLogger("sport-coach.reminders")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DEFAULT_TIME = "12:00"
LEAD_RANGE = (5, 720)
RETRY_AFTER = timedelta(minutes=5)  # après un échec d'envoi : nouvel essai, sans insister à chaque tour


def tz() -> ZoneInfo:
    return ZoneInfo(os.environ.get("APP_TIMEZONE") or "Europe/Paris")


def chosen_time(row: dict[str, Any], prefs: dict[str, Any]) -> str | None:
    """Heure propre à la séance, sinon celle du jour de la semaine ; None si rien n'a été choisi."""
    for v in ((row["details"] or {}).get("time"), (prefs.get("session_times") or {}).get(str(row["day"].weekday()))):
        if isinstance(v, str) and TIME_RE.match(v):
            return v
    return None


def start_of(row: dict[str, Any], prefs: dict[str, Any]) -> datetime:
    h, m = (chosen_time(row, prefs) or DEFAULT_TIME).split(":")
    return datetime.combine(row["day"], time(int(h), int(m)), tz())


def due(rows: list[dict[str, Any]], prefs: dict[str, Any], now: datetime) -> list[tuple[datetime, list[dict[str, Any]]]]:
    """Créneaux dont le rappel est à envoyer : entre l'heure du rappel et celle de la séance (un serveur redémarré rattrape son retard, jamais après le début)."""
    lead = timedelta(minutes=min(max(int(prefs.get("reminder_lead_min") or 45), LEAD_RANGE[0]), LEAD_RANGE[1]))
    slots: dict[datetime, list[dict[str, Any]]] = {}
    for r in rows:
        if r["status"] == "planned":
            slots.setdefault(start_of(r, prefs), []).append(r)
    return [(at, slots[at]) for at in sorted(slots) if (at - lead).astimezone(UTC) <= now.astimezone(UTC) < at.astimezone(UTC)]


def message(at: datetime, rows: list[dict[str, Any]], now: datetime) -> tuple[str, str]:
    left = max(1, round((at.astimezone(UTC) - now.astimezone(UTC)).total_seconds() / 60))
    title = i18n.tr("Séance dans {n} min", n=left) if left < 90 else i18n.tr("Séance à {heure}", heure=at.strftime("%H:%M"))
    names = " + ".join((i18n.tr("Bonus") + " : " if (r["details"] or {}).get("optional") else "") + i18n.tr(r["title"]) for r in rows)
    return title, f"{names} · {at.strftime('%H:%M')} · {sum(r['duration_min'] for r in rows)} min"


def eve_message(rows: list[dict[str, Any]], prefs: dict[str, Any]) -> tuple[str, str]:
    """Rappel de la veille : type de séance dans le titre, détail et heure dans le texte."""
    from app.coach.week_ahead import session_type

    rows = sorted(rows, key=lambda r: start_of(r, prefs))
    kinds = " + ".join(dict.fromkeys(session_type(r) for r in rows))
    body = " + ".join((i18n.tr("Bonus") + " : " if (r["details"] or {}).get("optional") else "") + f"{i18n.tr(r['title'])} · {start_of(r, prefs):%H:%M} · {r['duration_min']} min" for r in rows)
    return i18n.tr("Demain : {x}", x=kinds), body


def remind_eve(repo: Repo, notifier: notify.Notifier, user_id: int, now: datetime, prefs: dict[str, Any]) -> int:
    """La veille au soir, à l'heure choisie : une seule notification pour les séances prévues le lendemain, jamais après minuit."""
    local = now.astimezone(tz())
    if not prefs["evening_enabled"] or local.strftime("%H:%M") < prefs["evening_time"]:
        return 0
    day = local.date() + timedelta(days=1)
    rows = [r for r in repo.list_sessions(user_id, day, day + timedelta(days=1)) if r["status"] == "planned"]
    kind = f"eve:{day.isoformat()}"
    failed = repo.last_notify(user_id, kind, ok_only=False)
    if not rows or repo.last_notify(user_id, kind) or (failed and datetime.now(UTC) - failed < RETRY_AFTER):
        return 0
    title, body = eve_message(rows, prefs)
    return int(notify.deliver(repo, notifier, user_id, kind, "push", title, body, prefs, url=f"/?session={rows[0]['id']}"))


def remind(repo: Repo, notifier: notify.Notifier, user_id: int, now: datetime) -> int:
    prefs = repo.get_prefs(user_id)
    if not notify.has_push_target(repo, user_id, prefs):
        return 0
    eve = remind_eve(repo, notifier, user_id, now, prefs)
    if not prefs["reminders_enabled"]:
        return eve
    today = now.astimezone(tz()).date()
    sent = eve
    for at, rows in due(repo.list_sessions(user_id, today, today + timedelta(days=2)), prefs, now):
        kind = f"reminder:{at.strftime('%Y-%m-%dT%H:%M')}"  # le journal sert de garde : un seul rappel réussi par créneau, même après un redémarrage
        failed = repo.last_notify(user_id, kind, ok_only=False)
        if repo.last_notify(user_id, kind) or (failed and datetime.now(UTC) - failed < RETRY_AFTER):
            continue
        title, body = message(at, rows, now)
        sent += notify.deliver(repo, notifier, user_id, kind, "push", title, body, prefs, url=f"/?session={rows[0]['id']}")
    return sent


def run_once(repo: Repo, notifier: notify.Notifier, now: datetime | None = None) -> int:
    now = now or datetime.now(tz())
    sent = 0
    for uid in repo.list_reminder_users():
        try:
            with i18n.use(repo.get_language(uid)):
                sent += remind(repo, notifier, uid, now)
        except Exception as e:  # noqa: BLE001 : une erreur ne doit jamais arrêter les autres utilisateurs
            log.warning("rappels utilisateur %s : %s", uid, type(e).__name__)
    return sent


def start(repo: Repo, notifier: notify.Notifier) -> threading.Thread | None:
    if os.environ.get("AUTO_NOTIFY", "") != "1":
        return None

    def loop() -> None:
        while True:
            try:
                run_once(repo, notifier)
            except Exception as e:  # noqa: BLE001 : base injoignable, on réessaie au tour suivant
                log.warning("cycle de rappels : %s", type(e).__name__)
            clock.sleep(30)

    t = threading.Thread(target=loop, name="coach-reminders", daemon=True)
    t.start()
    return t
