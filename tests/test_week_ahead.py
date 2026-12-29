"""Rappel la veille, préparation du dimanche et mail des objectifs de la semaine."""
from datetime import UTC, date, datetime, timedelta

import pytest

from app.coach import notify, reminders, week_ahead
from app.coach.llm import LLMError
from app.coach.reminders import tz
from app.questionnaire.models import Fact
from app.repo import MemoryRepo

SUN = date(2027, 1, 10)


class NoLLM:
    def complete(self, *a, **kw):
        raise LLMError("indisponible")


class Box:
    def __init__(self, fail=False):
        self.mails, self.pushes, self.fail = [], [], fail

    def email(self, to, title, body):
        if self.fail:
            raise notify.NotifyError("Le mail n'a pas pu être envoyé.")
        self.mails.append((title, body))

    def webpush(self, sub, title, body, url="/"):
        self.pushes.append((title, body, url))


def row(day, kind="strength_upper", title="Haut du corps A", **kw):
    return {"day": day, "kind": kind, "title": title, "duration_min": 52, "details": {}, "rules": [], "notes": [], **kw}


@pytest.fixture
def user():
    repo = MemoryRepo()
    uid = repo.create_user("x")
    facts = {"sports.practiced": ["running", "strength"], "constraints.training_days": 4, "body.weight_kg": 70, "body.height_cm": 175}
    repo.add_facts(uid, [Fact(key=k, value=v, source="manual") for k, v in facts.items()])
    repo.add_subscription(uid, "https://push.example.org/abcdefgh", "k" * 20, "a" * 10)
    repo.set_prefs(uid, {"email": "a@example.org", "email_enabled": True, "push_enabled": True})
    return repo, uid


def at(day, h, m=0):
    return datetime(day.year, day.month, day.day, h, m, tzinfo=tz())


def test_evening_reminder_names_the_type_once_and_only_when_due(user):
    repo, uid = user
    box, mon = Box(), SUN + timedelta(days=1)
    repo.add_sessions(uid, [row(mon), row(mon, "run_easy", "Footing facile", duration_min=30, details={"time": "18:00", "optional": True})])
    assert reminders.run_once(repo, box, at(SUN, 21)) == 0, "désactivé par défaut"
    repo.set_prefs(uid, {"evening_enabled": True, "evening_time": "20:00"})
    assert reminders.run_once(repo, box, at(SUN, 19, 59)) == 0
    assert reminders.run_once(repo, box, at(SUN, 20)) == 1 and reminders.run_once(repo, box, at(SUN, 20, 1)) == 0
    title, body, url = box.pushes[0]
    assert title == "Demain : Musculation + Course" and "Haut du corps A · 12:00 · 52 min" in body and "Bonus : Footing facile · 18:00" in body and url.startswith("/?session=")
    assert reminders.run_once(repo, box, at(mon, 20)) == 0, "rien le lendemain : pas de notification"


def test_sunday_prepares_an_empty_week_only_and_mails_its_goals(user):
    repo, uid = user
    repo.add_sessions(uid, [row(SUN - timedelta(days=3), status="done")])
    box = Box()
    week = lambda: repo.list_sessions(uid, SUN + timedelta(days=1), SUN + timedelta(days=8))  # noqa: E731
    repo.set_prefs(uid, {"email_enabled": False})  # notifications seules : le mail ne compte pas encore comme envoyé
    notify.run_once(repo, NoLLM(), Box(), at(SUN, 18))
    assert not week(), "sans l'option, rien n'est généré"
    repo.set_prefs(uid, {"auto_week": True, "email_enabled": True})
    notify.run_once(repo, NoLLM(), box, at(SUN, 18))
    made = [(s["id"], s["day"]) for s in week()]
    assert made and all(d > SUN for _, d in made)
    body = box.mails[0][1]
    assert body.startswith("OBJECTIFS DE LA SEMAINE DU 11/01") and "séries de travail" in body and "g de protéines" in body and "Lundi 11/01, 12:00" in body
    assert week_ahead.prepare(repo, uid, SUN) == 0 and [(s["id"], s["day"]) for s in week()] == made, "une semaine déjà prête n'est jamais refaite"


def test_a_stopped_plan_is_not_restarted_automatically(user):
    repo, uid = user
    repo.add_sessions(uid, [row(SUN - timedelta(days=30), status="done")])
    repo.set_prefs(uid, {"auto_week": True})
    box = Box()
    notify.run_once(repo, NoLLM(), box, at(SUN, 18))
    assert not repo.list_sessions(uid, SUN, None) and box.mails[0][0] == "Votre plan est en pause"


def test_a_failed_sunday_mail_is_sent_again_on_monday(user):
    repo, uid = user
    mon = SUN + timedelta(days=1)
    repo.add_sessions(uid, [row(mon + timedelta(days=1))])
    notify.run_once(repo, NoLLM(), Box(fail=True), at(SUN, 18))
    box = Box()
    notify.run_once(repo, NoLLM(), box, at(mon, 18))
    assert len(box.mails) == 1 and "SEMAINE DU 11/01" in box.mails[0][1]
    notify.run_once(repo, NoLLM(), box, at(mon, 18))
    assert len(box.mails) == 1, "une fois parti, il n'est pas renvoyé"
    assert repo.last_notify(uid, "digest") <= datetime.now(UTC)
