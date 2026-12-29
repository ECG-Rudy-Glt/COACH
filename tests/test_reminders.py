"""Rappels de séance, agenda privé et version courte : API et envoi."""
import logging
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.auth import reset_rate_limits
from app.coach import reminders
from app.coach.calendar import RedactToken, build_ics
from app.coach.notify import Gone, NotifyError
from app.main import app, get_repo
from app.repo import MemoryRepo

PARIS = ZoneInfo("Europe/Paris")
DAY = date(2027, 1, 4)  # lundi
PW = "un-mot-de-passe-solide"


class Phone:
    def __init__(self):
        self.sent, self.fail = [], None

    def available(self):
        return {"push": False, "webpush": True, "email": False}

    def webpush(self, sub, title, body, url="/"):
        if self.fail:
            raise self.fail
        self.sent.append((title, body, url))


def row(day=DAY, **kw):
    return {"day": day, "kind": "strength_upper", "title": "Haut du corps A", "duration_min": 50, "details": {}, "rules": [], "notes": [], **kw}


@pytest.fixture
def ctx():
    reset_rate_limits()
    repo = MemoryRepo()
    app.dependency_overrides[get_repo] = lambda: repo
    c = TestClient(app)
    uid = c.post("/auth/register", json={"name": "A", "email": "a@example.org", "password": PW}).json()["id"]
    yield c, uid, repo
    app.dependency_overrides.clear()


def subscribe(repo, uid):
    repo.add_subscription(uid, "https://web.push.apple.com/abcdefghijklmnop", "k" * 20, "a" * 10)


def at(h, m, day=DAY):
    return datetime(day.year, day.month, day.day, h, m, tzinfo=PARIS)


def test_reminder_is_sent_once_in_its_window(ctx):
    c, uid, repo = ctx
    subscribe(repo, uid)
    n = Phone()
    repo.add_sessions(uid, [row(), row(details={"optional": True}, title="Footing facile", duration_min=30)])
    assert reminders.run_once(repo, n, at(11, 20)) == 0  # rappels non activés
    r = c.put(f"/users/{uid}/coach/reminders", json={"enabled": True, "lead_min": 45, "times": {"0": "12:00"}})
    assert r.status_code == 200 and r.json()["reminders"] == {"enabled": True, "lead_min": 45, "times": {"0": "12:00"}, "evening_enabled": False, "evening_time": "20:00", "auto_week": False}
    assert reminders.run_once(repo, n, at(11, 14)) == 0
    assert reminders.run_once(repo, n, at(11, 15)) == 1
    assert reminders.run_once(repo, n, at(11, 16)) == 0  # une seule fois
    title, body, url = n.sent[0]
    assert title == "Séance dans 45 min" and body == "Haut du corps A + Bonus : Footing facile · 12:00 · 80 min" and url.startswith("/?session=")


def test_no_reminder_after_the_start_nor_for_done_sessions(ctx):
    c, uid, repo = ctx
    subscribe(repo, uid)
    n = Phone()
    repo.set_prefs(uid, {"reminders_enabled": True})
    repo.add_sessions(uid, [row()])
    assert reminders.run_once(repo, n, at(12, 0)) == 0
    sid = repo.list_sessions(uid, DAY, None)[0]["id"]
    repo.update_session(uid, sid, "done", None)
    assert reminders.run_once(repo, n, at(11, 30)) == 0
    repo.update_session(uid, sid, "skipped", None)
    assert reminders.run_once(repo, n, at(11, 30)) == 0 and not n.sent


def test_failure_is_retried_later_and_expired_device_is_removed(ctx, monkeypatch):
    c, uid, repo = ctx
    subscribe(repo, uid)
    n = Phone()
    repo.set_prefs(uid, {"reminders_enabled": True})
    repo.add_sessions(uid, [row()])
    n.fail = NotifyError("panne")
    assert reminders.run_once(repo, n, at(11, 20)) == 0
    n.fail = None
    assert reminders.run_once(repo, n, at(11, 21)) == 0  # pas d'insistance immédiate
    monkeypatch.setattr(reminders, "RETRY_AFTER", timedelta(0))
    assert reminders.run_once(repo, n, at(11, 26)) == 1
    n.fail = Gone("x")
    repo.add_sessions(uid, [row(DAY + timedelta(days=1))])
    assert reminders.run_once(repo, n, at(11, 20, DAY + timedelta(days=1))) == 0 and repo.list_subscriptions(uid) == []


def test_time_of_a_session_wins_and_lead_crosses_midnight(ctx):
    prefs = {"reminder_lead_min": 60, "session_times": {"0": "18:30", "1": "00:20"}}
    rows = [{**row(), "status": "planned", "details": {"time": "07:00"}}, {**row(DAY + timedelta(days=1)), "status": "planned"}]
    assert [x[0] for x in reminders.due(rows, prefs, at(6, 30))] == [at(7, 0)]
    assert [x[0] for x in reminders.due(rows, prefs, at(23, 30))] == [at(0, 20, DAY + timedelta(days=1))]


def test_reminder_settings_are_validated(ctx):
    c, uid, repo = ctx
    url = f"/users/{uid}/coach/reminders"
    assert c.put(url, json={"enabled": True}).status_code == 422  # aucun appareil
    for bad in ({"times": {"0": "25:00"}}, {"times": {"7": "12:00"}}, {"lead_min": 1}):
        assert c.put(url, json={"enabled": False, **bad}).status_code == 422
    assert c.put(f"/users/{uid + 1}/coach/reminders", json={"enabled": False}).status_code == 403
    c.put(url, json={"enabled": False, "times": {"2": "07:00"}})
    c.put(f"/users/{uid}/coach/notifications", json={})  # l'autre formulaire n'efface pas les rappels
    assert repo.get_prefs(uid)["session_times"] == {"2": "07:00"}


def test_calendar_link_is_private_renewable_and_revocable(ctx):
    c, uid, repo = ctx
    repo.add_sessions(uid, [row(date.today() + timedelta(days=1))])
    path = c.post(f"/users/{uid}/coach/calendar").json()["path"]
    token = path.split("/")[-1][:-4]
    assert token not in str(repo.get_prefs(uid)) and token not in str(c.get(f"/users/{uid}/coach/notifications").json())
    anon = TestClient(app)
    r = anon.get(path)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar") and "no-store" in r.headers["cache-control"] and "Haut du corps A" in r.text
    assert anon.post(f"/users/{uid}/coach/calendar").status_code == 401
    new = c.post(f"/users/{uid}/coach/calendar").json()["path"]
    assert anon.get(path).status_code == 404 and anon.get(new).status_code == 200
    c.delete(f"/users/{uid}/coach/calendar")
    assert anon.get(new).status_code == 404 and anon.get("/calendar/x.ics").status_code == 404


def test_ics_uses_utc_across_dst_escapes_and_folds():
    rows = [{**row(), "id": 1, "status": "planned", "title": "Côtes; long, " + "é" * 60}, {**row(date(2027, 7, 5)), "id": 2, "status": "done"},
            {**row(), "id": 3, "status": "skipped"}]
    ics = build_ics(rows, {"session_times": {}}, datetime(2027, 1, 1, tzinfo=UTC))
    assert "DTSTART:20270104T110000Z" in ics and "DTEND:20270104T115000Z" in ics and "DTSTART:20270705T100000Z" in ics
    assert "Côtes\\; long\\, " in ics and "SUMMARY:✓ Haut" in ics and "session-3@" not in ics
    assert all(len(line.encode()) <= 75 for line in ics.split("\r\n")) and ics.endswith("END:VCALENDAR\r\n")


def test_token_is_removed_from_the_access_log():
    rec = logging.LogRecord("uvicorn.access", 20, "", 0, '%s "%s %s"', ("1.2.3.4", "GET", "/calendar/secret-token.ics"), None)
    assert RedactToken().filter(rec) and "secret" not in rec.getMessage()


def test_move_with_time_and_short_version_through_the_api(ctx):
    c, uid, repo = ctx
    slots = [{"pattern": "h_press", "role": "compound", "sets": "4", "reps": "8-10", "rest": "2 à 3 min"}] * 4
    today = date.today()
    repo.add_sessions(uid, [row(today, details={"slots": slots})])
    sid = repo.list_sessions(uid, today, None)[0]["id"]
    base = f"/users/{uid}/plan/sessions/{sid}"
    assert c.patch(f"{base}/move", json={"day": today.isoformat(), "time": "7h"}).status_code == 422
    assert c.patch(f"{base}/move", json={"day": today.isoformat(), "time": "07:00"}).json()["session"]["time"] == "07:00"
    s = c.post(f"{base}/short").json()
    assert s["duration_min"] == 20 and len(s["details"]["slots"]) == 2 and s["time"] == "07:00" and not s["short_available"]
    assert c.post(f"{base}/short").status_code == 409
    back = c.delete(f"{base}/short").json()
    assert back["duration_min"] == 50 and len(back["details"]["slots"]) == 4 and back["time"] == "07:00"
    assert c.delete(f"{base}/short").status_code == 409
    c.patch(f"{base}/move", json={"day": (today + timedelta(days=1)).isoformat()})
    assert "time" not in repo.list_sessions(uid, today, None)[0]["details"]  # nouveau jour : l'heure habituelle reprend
    c.patch(base, json={"status": "done"})
    assert c.post(f"{base}/short").status_code == 409


def test_generation_after_a_layoff_opens_two_return_weeks(ctx):
    from app.questionnaire.models import Fact
    c, uid, repo = ctx
    repo.add_facts(uid, [Fact(key=k, value=v, source="manual") for k, v in {"sports.practiced": ["strength"], "constraints.training_days": 3, "strength.sessions_per_week": 3}.items()])
    old = repo.add_session(uid, {**row(date.today() - timedelta(days=45)), "status": "done", "logged": {}})
    assert old and c.post(f"/users/{uid}/plan/generate", json={}).json()["created"]
    cyc = [r["details"]["cycle"] for r in repo.list_sessions(uid, date.today(), None)]
    assert cyc and all(x["intro"] and x["label"] == "Reprise en douceur" for x in cyc)
