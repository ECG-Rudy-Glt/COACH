"""Semaine à venir : préparation automatique le dimanche (sur demande de l'utilisateur) et objectifs chiffrés du mail hebdomadaire. Déterministe, sans LLM."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from app import i18n
from app.coach.reminders import start_of
from app.repo import Repo

MAX_GOALS = 4


def next_monday(today: date) -> date:
    return today + timedelta(days=7 - today.weekday())


def prepare(repo: Repo, user_id: int, today: date) -> int:
    """Génère la semaine suivante si elle est vide. Une semaine déjà préparée ou modifiée n'est jamais touchée. Retourne le nombre de séances créées."""
    from app.plan.api import generate_week

    monday = next_monday(today)
    if repo.list_sessions(user_id, monday, monday + timedelta(days=7)):
        return 0
    return int(generate_week(repo, user_id, today)["created"])


def _day(d: date) -> str:
    names = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
    return f"{i18n.tr(names[d.weekday()]).capitalize()} {d.strftime('%d/%m')}"


def goals_text(repo: Repo, user_id: int, today: date) -> str:
    """Objectifs de la semaine qui suit `today` : phase, séances, volume, nutrition, échéances. Vide s'il n'y a aucune séance."""
    from app.nutrition import engine as eng
    from app.nutrition.api import _profile

    monday = next_monday(today)
    rows = sorted((s for s in repo.list_sessions(user_id, monday, monday + timedelta(days=7)) if s["status"] != "skipped"), key=lambda s: (s["day"], s["id"]))
    if not rows:
        return ""
    prefs = repo.get_prefs(user_id)
    core = [s for s in rows if not (s["details"] or {}).get("optional")]
    lines = [i18n.tr("OBJECTIFS DE LA SEMAINE DU {x}", x=monday.strftime("%d/%m"))]
    label = next((s["details"]["cycle"]["label"] for s in rows if (s["details"] or {}).get("cycle")), None)
    if label:
        lines.append(i18n.tr("Phase : ") + i18n.tr(label))
    lines.append(i18n.tr("- {x} séance(s) essentielle(s)", x=len(core)) + (i18n.tr(" et {x} en bonus", x=len(rows) - len(core)) if len(rows) > len(core) else ""))
    run = sum(s["duration_min"] for s in rows if s["kind"].startswith("run_"))
    sets = sum(int(sl["sets"]) for s in rows for sl in (s["details"] or {}).get("slots", []) if sl.get("role") != "core")
    if sets:
        lines.append(i18n.tr("- Musculation : {x} séries de travail", x=sets))
    if run:
        lines.append(i18n.tr("- Course : {x} min au total", x=run))
    p, _ = _profile(repo, user_id, today, monday)
    if not p.blocked_reason:
        a, b = eng.targets(p, "training"), eng.targets(p, "rest")
        lines.append(i18n.tr("- Nutrition : environ {x} kcal les jours d'entraînement, {y} les jours de repos, {z} g de protéines par jour", x=a["kcal"], y=b["kcal"], z=a["protein_g"]))
    lines += ["", i18n.tr("Séances :")]
    for s in rows:
        at, d = start_of(s, prefs), s["details"] or {}
        extra = d.get("format") or (d.get("zone") if s["kind"].startswith("run_") else None)
        tail = (f" ({i18n.tr(extra)})" if extra else "") + (f" [{i18n.tr('Bonus')}]" if d.get("optional") else "")
        lines.append(f"- {_day(s['day'])}, {at.strftime('%H:%M')} : {i18n.tr(s['title'])}, {s['duration_min']} min{tail}")
    dated = [g for g in repo.list_goals(user_id, "active") if g.get("target_date") and g["target_date"] >= monday][:MAX_GOALS]
    if dated:
        lines += ["", i18n.tr("Caps à tenir :")]
        lines += [i18n.tr("- {x} : dans {n} semaine(s)", x=g["title"], n=max((g["target_date"] - monday).days // 7, 0)) for g in dated]
    return "\n".join(lines)


def session_type(s: dict[str, Any]) -> str:
    kind = s["kind"]
    return i18n.tr("Musculation" if kind.startswith("strength_") and kind != "strength_crossfit" else "Course" if kind.startswith("run_") else "Séance")
