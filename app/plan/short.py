"""Séance minimum (G21) : version de 20 minutes d'une séance prévue, réversible. Déterministe, sans LLM."""
from __future__ import annotations

from typing import Any

SHORT_MIN = 20
NOTE = "Version courte (G21) : 20 minutes suffisent pour garder le rythme, la séance compte comme faite."


def shorten(row: dict[str, Any]) -> dict[str, Any] | None:
    """Changements à appliquer à une séance prévue ; None si elle n'a pas de version courte (déjà courte, conditionnement, sport libre)."""
    d = row["details"] or {}
    if d.get("short") or row["duration_min"] <= SHORT_MIN:
        return None
    kept = {"kind": row["kind"], "title": row["title"], "duration_min": row["duration_min"], "details": d, "notes": list(row["notes"] or [])}
    if row["kind"].startswith("run_"):
        details = {k: v for k, v in d.items() if k not in ("format", "vert_m", "zone") or (k == "zone" and row["kind"] != "run_quality")}
        kind, title = "run_easy", "Footing court"  # pas d'intensité ni de côtes sans échauffement complet
    elif d.get("slots"):
        main = [s for s in d["slots"] if s["role"] == "compound"][:2] or d["slots"][:2]
        slots = [{**{k: v for k, v in s.items() if k not in ("pair", "pair_with")}, "sets": str(min(int(s["sets"]), 3)), "rest": "1 à 1 min 30"} for s in main]
        details, kind, title = {**d, "slots": slots}, row["kind"], row["title"]
    else:
        return None
    return {"kind": kind, "title": title, "duration_min": SHORT_MIN, "details": {**details, "short": kept}, "notes": [*kept["notes"], NOTE]}


def restore(row: dict[str, Any]) -> dict[str, Any] | None:
    """Séance d'origine ; un déplacement fait entre-temps est conservé."""
    d = row["details"] or {}
    kept = d.get("short")
    if not kept:
        return None
    return {**kept, "details": {**kept["details"], **{k: d[k] for k in ("moved_from", "time") if k in d}}}
