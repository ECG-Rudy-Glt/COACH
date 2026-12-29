"""Plan nutritionnel de la semaine (N13 à N16) et mail des objectifs."""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import evidence, i18n
from app.coach import service
from app.main import app, get_repo
from app.nutrition import engine as eng
from app.nutrition import menu
from app.repo import MemoryRepo

MON = date(2027, 1, 4)
FACTS = {"body.sex_for_calc": "homme", "body.birth_year": 1996, "body.height_cm": 172, "body.weight_kg": 72, "constraints.work_activity": "sédentaire", "goal.weight_direction": "perdre",
         "goal.target_weight_kg": 69, "goal.target_date": "2027-04-30"}
SESSIONS = [{"day": MON + timedelta(days=i), "kind": k, "title": t, "duration_min": d, "status": "planned", "details": {}}
            for i, k, t, d in ((0, "strength_upper", "Haut du corps A", 52), (1, "run_easy", "Footing facile", 30), (3, "strength_lower", "Jambes et gainage", 50))]


def plan(facts=None, kg=None, prefs=None):
    f = {**FACTS, **(facts or {})}
    return menu.week_plan(eng.build_profile(f, MON, kg, SESSIONS, None), f, SESSIONS, prefs or {}, MON)


def rate(**kw):
    return eng.loss_rate(eng.NutritionProfile(**{"weight_kg": 70, "direction": "perdre", **kw}))


def test_loss_rate_follows_the_goal_date_within_bounds():
    assert rate(target_kg=66.5, goal_weeks=20) == pytest.approx(3.5 / 20 / 70)
    assert rate(target_kg=69.8, goal_weeks=40) == eng.MIN_RATE, "jamais sous le bruit des pesées"
    fast = rate(target_kg=60, goal_weeks=4)
    assert fast * 70 * eng.KCAL_PER_KG / 7 <= eng.MAX_DEFICIT + 1, "objectif trop proche : déficit borné"
    assert rate(target_kg=60, goal_weeks=-3) == rate(target_kg=60) == fast, "date passée ou absente : rythme maximal"
    assert rate(target_kg=70, goal_weeks=10) == 0, "poids cible atteint : maintien"
    assert rate(weight_kg=120) == pytest.approx(0.005), "gros gabarit : 0,5 % par semaine reste permis"


def test_days_match_the_targets_and_never_repeat_a_dish():
    p = plan()
    assert [d["load"] for d in p["days"]] == ["training", "training", "rest", "training", "rest", "rest", "rest"]
    for d in p["days"]:
        assert abs(d["totals"]["kcal"] - d["target"]["kcal"]) <= 0.03 * d["target"]["kcal"], d["day"]
        assert d["totals"]["protein_g"] >= 0.93 * d["target"]["protein_g"] and len(d["meals"]) == 4 and d["totals"]["fiber_g"] >= 25
    mains = [m["title"] for d in p["days"] for m in d["meals"] if m["slot"] in ("déjeuner", "dîner")]
    assert len(set(mains)) == 14 and p["shopping"] and p["warning"] is None
    egg = next(it for s in p["shopping"] for it in s["items"] if it["name"] == "œufs")
    assert egg["units"] * 50 == egg["grams"]


def test_meals_are_placed_around_the_session():
    noon = {m["slot"]: m["note"] for m in plan()["days"][0]["meals"]}
    assert noon["déjeuner"] == "Après la séance" and "avant" in noon["collation"]
    evening = {m["slot"]: m["note"] for m in plan(prefs={"session_times": {"0": "18:30"}})["days"][0]["meals"]}
    assert evening["dîner"] == "Après la séance" and evening["déjeuner"] is None


@pytest.mark.parametrize("diet", list(menu.DIET_TAGS))
@pytest.mark.parametrize("allergy", ["aucune", *menu.ALLERGY_TAGS])
def test_exclusions_are_always_respected(diet, allergy):
    p = plan({"health.diet": [diet], "health.food_allergies": [allergy]})
    banned = menu.DIET_TAGS[diet] | menu.ALLERGY_TAGS.get(allergy, set())
    db = menu.foods()
    used = {it["id"] for d in p["days"] for m in d["meals"] for it in m["items"]}
    assert used and not any(set(db[i]["tags"]) & banned for i in used)
    for d in p["days"]:
        assert d["totals"]["kcal"] <= 1.05 * d["target"]["kcal"]
        assert d["totals"]["protein_g"] >= 0.9 * d["target"]["protein_g"] or p["warning"]


def test_unknown_allergy_or_protected_profile_gets_no_menu():
    p = plan({"health.food_allergies": ["fraises"]})
    assert not p["days"] and "fraises" in p["reason"] and p["guidelines"]
    q = plan({"health.conditions": ["trouble alimentaire passé"]})
    text = str(q)
    assert not q["days"] and q["targets"] is None and "kcal" not in text and "éficit moyen" not in text


def test_food_table_and_guideline_sources_are_consistent():
    db = menu.foods()
    for d in [*menu.BREAKFASTS, *menu.MAINS, *menu.MORE_MAINS, *menu.SNACKS]:
        assert {d.main[0], d.carb[0], *(i for i, _ in d.fixed)} <= set(db)
    for i, f in db.items():
        assert abs(4 * f["protein"] + 4 * f["carbs"] + 9 * f["fat"] - f["kcal"]) <= max(0.25 * f["kcal"], 15), i
    known = {e["id"] for e in evidence.load_evidence(service.ROOT / "data" / "evidence", set(service.rules()))}
    assert {s for g in plan()["guidelines"] for s in g["sources"]} <= known and {r for g in plan()["guidelines"] for r in g["rules"]} <= set(service.rules())


def test_every_text_of_the_plan_is_translated():
    en = i18n.dictionary("en")
    texts = {f["name"] for f in menu.foods().values()} | {f["shelf"] for f in menu.foods().values()} | {d.title for d in [*menu.BREAKFASTS, *menu.MAINS, *menu.MORE_MAINS, *menu.SNACKS]}
    for g in plan()["guidelines"]:
        texts |= {g["title"], *g["points"], *(r["label"] for r in g["refs"])}
    same = {"kiwi", "orange", "quinoa", "tempeh", "feta", "courgettes"}
    assert not [t for t in texts if en.lookup(t) == t and t not in same]


@pytest.fixture
def client():
    from app.auth import reset_rate_limits

    reset_rate_limits()
    repo = MemoryRepo()
    app.dependency_overrides[get_repo] = lambda: repo
    yield TestClient(app), repo
    app.dependency_overrides.clear()


def test_plan_route_is_private_and_opens_the_next_planned_week(client):
    c, repo = client
    uid = c.post("/auth/register", json={"name": "A", "email": "np@example.org", "password": "un-mot-de-passe-solide"}).json()["id"]
    nxt = date.today() + timedelta(days=8)
    repo.add_sessions(uid, [{"day": nxt, "kind": "run_easy", "title": "Footing", "duration_min": 40, "details": {}, "rules": [], "notes": []}])
    r = c.get(f"/users/{uid}/nutrition/plan").json()
    assert r["week"] == (nxt - timedelta(days=nxt.weekday())).isoformat() and r["weight_logged"] is False
    assert any(s["url"].startswith("https://") for g in r["guidelines"] for s in g["sources"])
    assert c.get(f"/users/{uid}/nutrition/plan?week=2020-01-01").status_code == 422
    assert c.get(f"/users/{uid + 1}/nutrition/plan").status_code in (403, 404) and TestClient(app).get(f"/users/{uid}/nutrition/plan").status_code == 401


def test_a_short_return_week_still_has_training_days():
    """Les séances de reprise durent 30 à 45 min : elles restent des jours d'entraînement, pas une version de 20 min."""
    loads = [menu.week_plan(eng.build_profile(FACTS, MON, None, SESSIONS, None), FACTS, [{**SESSIONS[0], "duration_min": n}], {}, MON)["days"][0]["load"] for n in (40, 31, 30, 20)]
    assert loads == ["training", "training", "training", "rest"]
