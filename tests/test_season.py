"""Reprise, séances bonus, version courte et durée réelle : règles G21 à G26."""
from datetime import date, timedelta

import pytest

from app.plan.cycles import return_anchor
from app.plan.engine import build_profile, plan_weeks
from app.plan.level import recent_run_minutes, strength_ratio
from app.plan.short import restore, shorten
from app.plan.strength import estimate_minutes, fit, session_plan
from app.stats.regularity import week_rows

MON = date(2027, 1, 4)
FACTS = {"sports.practiced": ["running", "strength"], "constraints.training_days": 5, "constraints.core_sessions": 4, "constraints.weekday_session_max_min": 50,
         "constraints.weekend_session_max_min": 120, "multisport.priority": "strength", "multisport.same_day": "non", "multisport.preferred_run_days": ["mardi", "samedi", "dimanche"],
         "multisport.preferred_strength_days": ["lundi", "jeudi", "vendredi"], "strength.sessions_per_week": 3, "strength.level": "intermédiaire", "history.recent_break": "oui autre raison",
         "running.weekly_km_8w": 12, "running.weekly_km_12m": 20, "running.weeks_since_last_run": 0, "running.best_10k_min": 46, "estimate.strength_ratio": 0.8}
GOAL = {"title": "10 km", "kind": "performance", "status": "active", "priority": "principal", "target_date": date(2027, 9, 26),
        "details": {"distance_km": 10, "target_value": 40, "unit": "min"}}


def week(monday, anchor, facts=None, goals=(GOAL,)):
    """Une semaine générée seule, comme le fait l'application."""
    p = build_profile({**FACTS, **(facts or {})}, list(goals), monday)
    return plan_weeks(p, monday, 1, start=monday, anchor=anchor)


ANCHOR = MON + timedelta(weeks=2)


def shape(ss):
    return [(s.date.weekday(), s.kind) for s in ss]


def test_one_session_a_day_on_the_preferred_days_with_a_weekend_bonus():
    ss = week(MON, ANCHOR)
    assert shape(ss) == [(0, "strength_upper"), (1, "run_easy"), (3, "strength_lower"), (4, "strength_upper"), (5, "run_long")]
    assert [s.kind for s in ss if s.details.get("optional")] == ["run_long"]  # priorité musculation : la sortie longue est le bonus
    assert all(s.duration_min <= 55 for s in ss if s.kind.startswith("strength"))


def test_two_return_weeks_then_the_first_block_starts():
    for k in (0, 1):
        ss = week(MON + timedelta(weeks=k), ANCHOR)
        st = [s for s in ss if s.kind.startswith("strength")]
        assert all(s.details["cycle"]["label"] == "Reprise en douceur" and "G22" in s.rules for s in st)
        lifts = [sl for s in st for sl in s.details["slots"] if sl["role"] != "core"]
        assert {sl["light"] for sl in lifts} == {(0.9, 0.95)[k]} and {sl["rir"] for sl in lifts} == {("3", "2-3")[k]}, "deux paliers"
        assert not any(s.kind == "run_quality" for s in ss)
    third = week(ANCHOR, ANCHOR)
    assert third[0].details["cycle"]["label"].startswith("Bloc 1 · semaine 1/") and not any("light" in sl for sl in third[0].details["slots"])


def test_running_leads_the_threshold_block_and_the_easy_run_becomes_the_bonus():
    ss = week(date(2027, 5, 10), ANCHOR, {"estimate.run_week_min": 130})
    kinds = [s.kind for s in ss]
    assert sum(k.startswith("strength") for k in kinds) == 2 and "run_quality" in kinds and "run_long" in kinds  # G23
    assert [s.kind for s in ss if s.details.get("optional")] == ["run_easy"]
    secondary = week(date(2027, 5, 10), ANCHOR, goals=[{**GOAL, "priority": "si possible"}])
    assert sum(s.kind.startswith("strength") for s in secondary) == 3  # objectif secondaire : la musculation garde ses 3 séances


def test_quality_session_exists_when_weeks_are_generated_one_by_one():
    assert not any(s.kind == "run_quality" for s in week(ANCHOR, ANCHOR))
    assert any(s.kind == "run_quality" for s in week(ANCHOR + timedelta(weeks=9), ANCHOR, {"estimate.run_week_min": 130}))


def test_volume_grows_from_the_weeks_really_run_when_generating_one_week_at_a_time():
    """G27 : simulation de 30 semaines suivies à la lettre, une génération par semaine."""
    ran, volumes = 60.0, []
    for k in range(30):
        monday = MON + timedelta(weeks=k)
        ss = week(monday, ANCHOR, {"estimate.run_week_min": max(volumes[-3:], default=ran), "running.weekly_km_8w": 10})
        volumes.append(sum(s.duration_min for s in ss if s.kind.startswith("run_")))
    assert max(volumes[20:]) >= 120  # le volume n'est plus figé
    best = ran
    for i, v in enumerate(volumes):
        assert v <= best * 1.16 + 5, (i, volumes)  # G1, G3 : jamais de saut
        best = max([ran, *volumes[max(0, i - 2):i + 1]])


def test_injury_and_missed_runs_do_not_grow_the_volume():
    hurt = week(ANCHOR, ANCHOR, {"estimate.run_week_min": 100, "history.injuries": ["genou"]})
    assert sum(s.duration_min for s in hurt if s.kind.startswith("run_")) <= 101
    assert recent_run_minutes([{"sport": "run", "day": MON - timedelta(days=40), "duration_s": 9000}, {"sport": "bike", "day": MON, "duration_s": 9000}], MON) == 0


def test_return_anchor_needs_a_real_layoff():
    assert return_anchor(None, MON) is None and return_anchor(MON - timedelta(days=27), MON) is None
    assert return_anchor(MON - timedelta(days=28), MON) == MON + timedelta(weeks=2)


def _done(day, minutes, n=5, **details):
    return {"day": day, "kind": "strength_upper", "status": "done", "details": {"slots": [{"role": "compound", "sets": "3"}] * n, **details}, "logged": {"minutes": minutes}}


def test_strength_ratio_is_a_bounded_median_of_real_sessions():
    assert strength_ratio([_done(MON, 50), _done(MON, 50)]) is None
    assert strength_ratio([_done(MON, 59), _done(MON, 58), _done(MON, 600)]) == round(59 / estimate_minutes(_done(MON, 59)["details"]["slots"]), 2)
    assert strength_ratio([_done(MON, 20)] * 3) == 0.8
    assert strength_ratio([_done(MON, 20, short={"kind": "x"})] * 5) is None


def _row(kind="strength_upper", **kw):
    slots = [{"role": r, "sets": "4", "rest": "2 à 3 min"} for r in ("compound", "compound", "compound", "accessory", "core")]
    return {"kind": kind, "title": "Haut du corps A", "duration_min": 52, "details": {"slots": slots} if kind.startswith("strength") else {"zone": "z", "format": "4 × 8 min"}, "notes": ["x"], **kw}


def test_short_version_and_way_back():
    row = _row()
    out = shorten(row)
    assert out["duration_min"] == 20 and len(out["details"]["slots"]) == 2 and {s["sets"] for s in out["details"]["slots"]} == {"3"}
    assert shorten(out) is None and shorten(_row(duration_min=20)) is None and shorten(_row("strength_crossfit", details={"blocks": []})) is None
    moved = {**out, "details": {**out["details"], "moved_from": "2027-01-04"}}
    back = restore(moved)
    assert back["duration_min"] == 52 and len(back["details"]["slots"]) == 5 and back["details"]["moved_from"] == "2027-01-04" and back["notes"] == ["x"]
    run = shorten(_row("run_quality"))
    assert run["kind"] == "run_easy" and "format" not in run["details"] and "zone" not in run["details"]
    assert restore(row) is None


@pytest.mark.parametrize("bonus,planned,done", [("planned", 1, 1), ("done", 1, 2)])
def test_missed_bonus_does_not_weigh_on_regularity(bonus, planned, done):
    rows = week_rows([{"day": MON, "status": "done", "details": {}}, {"day": MON, "status": bonus, "details": {"optional": True}}], MON + timedelta(days=7), 2)
    assert (rows[0]["planned"], rows[0]["done"], rows[0]["met"]) == (planned, done, True)


def _volume(sessions):
    out = {}
    for s in sessions:
        for sl in s.details.get("slots", []):
            out[sl["pattern"]] = out.get(sl["pattern"], 0) + int(sl["sets"])
    return out


def test_fifty_minutes_keep_a_full_muscle_building_volume():
    """M1, M22 : la limite de temps ne doit plus vider les séances (épaules, bras et mollets disparaissaient)."""
    for w in (0, 1, 3, 4):  # hors semaines allégées
        ss = week(ANCHOR + timedelta(weeks=w), ANCHOR)
        v = _volume(ss)
        assert v["h_press"] + v["incline_press"] >= 8 and v["v_pull"] + v["h_pull"] >= 10 and v["hinge"] >= 4, (w, v)
        assert {"lateral", "rear_delt", "biceps", "triceps", "calves"} <= set(v), (w, v)
        assert all(s.duration_min <= 55 for s in ss if s.kind.startswith("strength"))


def test_pairs_come_before_cuts_and_never_touch_the_first_lift():
    slots, cut = fit(session_plan("upper_a", False), "upper_a", 200)
    assert not cut and not any("pair" in sl for sl in slots), "assez de temps : séries classiques"
    slots, _ = fit(session_plan("upper_a", False), "upper_a", 55)
    assert "pair" not in slots[0] and sum("pair" in sl for sl in slots) == 4 and len(slots) >= 6
    for limit in (45, 30, 15, 1):
        slots, cut = fit(session_plan("upper_b", False, build=2), "upper_b", limit)
        pairs = [sl["pair"] for sl in slots if "pair" in sl]
        assert cut and len(slots) >= 2 and all(pairs.count(p) == 2 for p in pairs) and all(int(sl["sets"]) >= 2 for sl in slots), limit
