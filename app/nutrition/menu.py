"""Plan nutritionnel de la semaine (docs/rules.md N14 à N16) : repas en grammes, liste de courses et repères. Déterministe, sans LLM.

Les cibles viennent de `engine.targets` ; ici on les répartit en repas, puis on calcule les quantités à partir de data/foods.yaml (USDA FoodData Central).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.coach.reminders import start_of
from app.nutrition import engine as eng

FOODS_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "foods.yaml"
# N14 : part de l'énergie et des protéines par repas (4 prises)
SHARES = {"petit-déjeuner": (0.24, 0.23), "déjeuner": (0.32, 0.31), "collation": (0.14, 0.16), "dîner": (0.30, 0.30)}
STEP_G = 5
UNIT_G = {"egg": 50}  # aliments comptés à la pièce
BIG_EATER_KG = 70  # au-delà, les portions maximales suivent le poids
PROTEIN_WARN = 0.9
TRAINING_MIN = 45  # durée à partir de laquelle un jour compte comme jour d'entraînement (N3)
DIET_TAGS = {"végétarien": {"viande", "poisson"}, "végétalien": {"viande", "poisson", "œufs", "lait"}, "sans gluten": {"gluten"}, "sans lactose": {"lait"},
             "halal": set(), "casher": set()}
ALLERGY_TAGS = {"arachides": {"arachides"}, "fruits à coque": {"fruits à coque"}, "œufs": {"œufs"}, "poisson": {"poisson"},
                "crustacés": set(), "soja": {"soja"}, "lait": {"lait"}, "gluten": {"gluten"}}
NONE = {"aucun", "aucune"}


@dataclass(frozen=True)
class Dish:
    title: str
    main: tuple[str, int, int]  # aliment protéiné ajusté : (id, minimum, maximum) en grammes
    carb: tuple[str, int, int]  # féculent ajusté
    fixed: tuple[tuple[str, int], ...]


BREAKFASTS = [
    Dish("Bol de yaourt, avoine et fruits rouges", ("greek_yogurt", 100, 350), ("oats", 20, 120), (("berries", 125), ("walnuts", 15))),
    Dish("Œufs, pain complet, yaourt et kiwi", ("greek_yogurt", 0, 300), ("wholemeal_bread", 30, 160), (("egg", 100), ("kiwi", 100))),
    Dish("Porridge au yaourt, banane et amandes", ("greek_yogurt", 100, 350), ("oats", 20, 120), (("banana", 100), ("almonds", 15))),
    Dish("Tofu brouillé, pain complet et orange", ("tofu", 60, 220), ("wholemeal_bread", 30, 160), (("orange", 150), ("tomatoes", 80))),
    Dish("Tofu poêlé, sarrasin et fruits rouges", ("tofu", 60, 220), ("buckwheat", 60, 350), (("berries", 125),)),
    Dish("Œufs, sarrasin et orange", ("egg", 100, 200), ("buckwheat", 60, 350), (("orange", 150),)),
    Dish("Salade de pois chiches, sarrasin et orange", ("chickpeas", 100, 250), ("buckwheat", 60, 250), (("orange", 150),)),
]
# 14 plats : le déjeuner et le dîner d'une semaine les parcourent tous une fois ; le plat n + 7 accompagne le plat n, jamais deux fois la même viande.
# Une semaine : 2 poissons gras, 2 maigres, légumes secs 4 fois, viande rouge 2 fois au plus.
MAINS = [
    Dish("Poulet, riz complet et brocoli", ("chicken", 60, 230), ("rice", 60, 420), (("broccoli", 200), ("olive_oil", 10))),
    Dish("Saumon, pommes de terre et épinards", ("salmon", 80, 200), ("potato", 100, 600), (("spinach", 200),)),
    Dish("Bœuf, pâtes complètes et courgettes à la tomate", ("beef", 60, 200), ("pasta", 60, 380), (("zucchini", 150), ("tomatoes", 100), ("olive_oil", 5))),
    Dish("Lentilles, riz complet, carottes et feta", ("lentils", 150, 380), ("rice", 40, 300), (("carrots", 150), ("feta", 40), ("rapeseed_oil", 5))),
    Dish("Cabillaud, riz complet et haricots verts", ("cod", 80, 260), ("rice", 60, 420), (("green_beans", 200), ("olive_oil", 10))),
    Dish("Dinde, quinoa et poivron", ("turkey", 60, 230), ("quinoa", 60, 420), (("pepper", 150), ("salad", 60), ("rapeseed_oil", 10))),
    Dish("Omelette, pommes de terre et salade", ("egg", 120, 240), ("potato", 100, 600), (("salad", 80), ("tomatoes", 150), ("rapeseed_oil", 5))),
    Dish("Thon, pois chiches, semoule et crudités", ("tuna", 60, 200), ("couscous", 40, 350), (("chickpeas", 80), ("tomatoes", 150), ("pepper", 80), ("olive_oil", 10))),
    Dish("Tofu, riz complet et brocoli", ("tofu", 80, 260), ("rice", 60, 420), (("broccoli", 200), ("rapeseed_oil", 5))),
    Dish("Sardines, pommes de terre et haricots verts", ("sardines", 60, 180), ("potato", 100, 600), (("green_beans", 200),)),
    Dish("Poulet, semoule, pois chiches et légumes", ("chicken", 60, 220), ("couscous", 40, 350), (("chickpeas", 80), ("carrots", 100), ("zucchini", 100), ("olive_oil", 10))),
    Dish("Chili de bœuf et haricots rouges, riz complet", ("beef", 60, 180), ("rice", 40, 350), (("kidney_beans", 100), ("tomatoes", 150), ("pepper", 80), ("olive_oil", 5))),
    Dish("Poulet, pâtes complètes, tomates et salade", ("chicken", 60, 230), ("pasta", 60, 380), (("tomatoes", 150), ("salad", 60), ("olive_oil", 10))),
    Dish("Dinde, patate douce et épinards", ("turkey", 60, 230), ("sweet_potato", 100, 600), (("spinach", 200), ("olive_oil", 10))),
]
# Plats ajoutés quand un régime ou une allergie écarte une grande partie des précédents.
MORE_MAINS = [
    Dish("Tempeh, quinoa et poivron", ("tempeh", 80, 220), ("quinoa", 60, 420), (("pepper", 150), ("salad", 60), ("rapeseed_oil", 5))),
    Dish("Haricots rouges, riz complet et poivron", ("kidney_beans", 150, 380), ("rice", 40, 300), (("pepper", 150), ("tomatoes", 100), ("olive_oil", 10))),
    Dish("Lentilles, pommes de terre et carottes", ("lentils", 150, 400), ("potato", 60, 400), (("carrots", 150), ("rapeseed_oil", 10))),
    Dish("Pois chiches, quinoa et courgettes", ("chickpeas", 120, 320), ("quinoa", 40, 300), (("zucchini", 200), ("tomatoes", 100), ("olive_oil", 5))),
    Dish("Tofu, sarrasin et haricots verts", ("tofu", 80, 260), ("buckwheat", 60, 400), (("green_beans", 200), ("rapeseed_oil", 5))),
]
SNACKS = [
    Dish("Yaourt, banane et amandes", ("greek_yogurt", 100, 350), ("banana", 60, 250), (("almonds", 10),)),
    Dish("Yaourt, pomme et noix", ("greek_yogurt", 100, 350), ("apple", 80, 300), (("walnuts", 10),)),
    Dish("Œufs durs, pain complet et pomme", ("egg", 100, 150), ("wholemeal_bread", 0, 80), (("apple", 120),)),
    Dish("Boisson au soja, banane et beurre de cacahuète", ("soy_milk", 200, 500), ("banana", 60, 250), (("peanut_butter", 10),)),
    Dish("Boisson au soja et banane", ("soy_milk", 200, 500), ("banana", 60, 250), ()),
    Dish("Pois chiches et pomme", ("chickpeas", 80, 200), ("apple", 80, 250), ()),
]
PUBLIC_REFS = {"mangerbouger": {"label": "Manger Bouger (Santé publique France) : recommandations pour les adultes",
                                "url": "https://www.mangerbouger.fr/l-essentiel/les-recommandations-sur-l-alimentation-l-activite-physique-et-la-sedentarite"},
               "alcool": {"label": "Santé publique France : repères de consommation d'alcool",
               "url": "https://www.santepubliquefrance.fr/alcool/comment-reduire-les-risques-de-la-consommation-dalcool"}}


@lru_cache(maxsize=1)
def foods() -> dict[str, dict[str, Any]]:
    return yaml.safe_load(FOODS_FILE.read_text(encoding="utf-8"))


def excluded_tags(facts: dict[str, Any]) -> tuple[set[str], list[str]]:
    """Aliments à écarter d'après le régime et les allergies ; et les réponses libres non reconnues (aucun menu n'est alors proposé)."""
    out: set[str] = set()
    unknown: list[str] = []
    for key, table in (("health.diet", DIET_TAGS), ("health.food_allergies", ALLERGY_TAGS)):
        raw = facts.get(key) or []
        for v in raw if isinstance(raw, list) else [raw]:
            name = str(v).strip().lower()
            if not name or name in NONE:
                continue
            if name in table:
                out |= table[name]
            else:
                unknown.append(str(v).strip()[:60])
    return out, unknown


def _allowed(dishes: list[Dish], banned: set[str]) -> list[Dish]:
    db = foods()
    return [d for d in dishes if not any(set(db[i]["tags"]) & banned for i in (d.main[0], d.carb[0], *(f for f, _ in d.fixed)))]


def _clamp(v: float, lo: int, hi: float, step: int = STEP_G) -> int:
    return int(min(max(round(v / step) * step, lo), hi // step * step))


def _nutrients(items: list[tuple[str, int]]) -> dict[str, float]:
    db = foods()
    return {k: sum(db[i][k] * g / 100 for i, g in items) for k in ("kcal", "protein", "carbs", "fat", "fiber")}


def portion(dish: Dish, kcal: float, protein: float, kg: float = BIG_EATER_KG) -> list[tuple[str, int]]:
    """Quantités du plat : aliment protéiné et féculent résolvent ensemble énergie et protéines (deux équations), puis sont bornés à des portions normales.

    L'énergie prime : une source de protéines riche en calories (légumes secs, œufs) ne fait pas dépasser le repas, le manque est repris par les repas suivants."""
    db, fix, scale = foods(), _nutrients(list(dish.fixed)), max(kg / BIG_EATER_KG, 1.0)
    (mid, mlo, mhi), (cid, clo, chi) = dish.main, dish.carb
    m, c = db[mid], db[cid]
    k, p = (kcal - fix["kcal"]) * 100, (protein - fix["protein"]) * 100
    det = m["kcal"] * c["protein"] - m["protein"] * c["kcal"]
    want = (k * c["protein"] - p * c["kcal"]) / det if det else mlo
    main = _clamp(min(want, (k - clo * c["kcal"]) / m["kcal"]), mlo, mhi * scale, UNIT_G.get(mid, STEP_G))
    carb = _clamp((k - main * m["kcal"]) / c["kcal"], clo, chi * scale)
    return [(i, g) for i, g in ((mid, main), (cid, carb), *dish.fixed) if g > 0]


def _meal_note(slot: str, hour: float | None, minutes: int) -> str | None:
    """N15 : place des repas autour de la séance."""
    if hour is None:
        return None
    end = hour + minutes / 60
    if hour < 10:
        return {"petit-déjeuner": "Après la séance"}.get(slot)
    if hour < 14.5:
        return {"collation": "Le matin, 1 à 2 h avant la séance", "déjeuner": "Après la séance"}.get(slot)
    return {"collation": "1 à 2 h avant la séance", "dîner": "Après la séance"}.get(slot) if end < 22 else None


def _day(targets: dict[str, Any], picks: dict[str, Dish], hour: float | None, minutes: int, kg: float) -> dict[str, Any]:
    db = foods()
    meals, done_k, done_p, share_k, share_p = [], 0.0, 0.0, 0.0, 0.0
    # les protéines les plus caloriques d'abord : chaque repas compense l'écart des précédents
    for slot in sorted(picks, key=lambda x: -db[picks[x].main[0]]["kcal"] / db[picks[x].main[0]]["protein"]):
        dish = picks[slot]
        share_k, share_p = share_k + SHARES[slot][0], share_p + SHARES[slot][1]
        items = portion(dish, targets["kcal"] * share_k - done_k, targets["protein_g"] * share_p - done_p, kg)
        n = _nutrients(items)
        done_k, done_p = done_k + n["kcal"], done_p + n["protein"]
        meals.append({"slot": slot, "title": dish.title, "note": _meal_note(slot, hour, minutes),
                      "items": [{"id": i, "name": db[i]["name"], "grams": g, "units": g // UNIT_G[i] if i in UNIT_G else None,
                      "raw_grams": round(g * db[i]["raw"] / STEP_G) * STEP_G if db[i].get("raw") else None} for i, g in items],
                      "kcal": round(n["kcal"]), "protein_g": round(n["protein"]), "carbs_g": round(n["carbs"]), "fat_g": round(n["fat"]), "fiber_g": round(n["fiber"])})
    order = ["petit-déjeuner", "collation", "déjeuner", "dîner"] if hour is not None and 10 <= hour < 14.5 else ["petit-déjeuner", "déjeuner", "collation", "dîner"]
    meals.sort(key=lambda m: order.index(m["slot"]))
    return {"meals": meals, "totals": {k: sum(m[k] for m in meals) for k in ("kcal", "protein_g", "carbs_g", "fat_g", "fiber_g")}}


def shopping(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Liste de courses : quantités de la semaine par rayon ; les féculents secs sont comptés crus."""
    db = foods()
    total: dict[str, float] = {}
    for d in days:
        for m in d["meals"]:
            for it in m["items"]:
                total[it["id"]] = total.get(it["id"], 0) + (it["grams"] * db[it["id"]].get("raw", 1))
    shelves: dict[str, list[dict[str, Any]]] = {}
    for i, g in total.items():
        shelves.setdefault(db[i]["shelf"], []).append({"name": re.sub(r" cuite?s?$", "", db[i]["name"]) if db[i].get("raw") else db[i]["name"],
            "units": round(g / UNIT_G[i]) if i in UNIT_G else None, "grams": int(-(-g // 10) * 10), "raw": bool(db[i].get("raw"))})
    return [{"shelf": s, "items": sorted(v, key=lambda x: x["name"])} for s, v in sorted(shelves.items())]


def _r(v: float, step: int = 5) -> int:
    return int(round(v / step) * step)


def guidelines(p: eng.NutritionProfile, train: dict[str, Any], rest: dict[str, Any]) -> list[dict[str, Any]]:
    """Lignes directrices (N1 à N16), chiffrées pour la personne. Un profil protégé (N7) n'a ni calories ni déficit."""
    kg = p.weight_kg
    out: list[dict[str, Any]] = []

    def add(title: str, points: list[str], rules: list[str], sources: list[str], refs: tuple[str, ...] = ()) -> None:
        out.append({"title": title, "points": points, "rules": rules, "sources": sources, "refs": [PUBLIC_REFS[r] for r in refs]})

    if not p.blocked_reason:
        pts = [f"Jour d'entraînement : environ {train['kcal']} kcal. Jour de repos : environ {rest['kcal']} kcal."]
        if train["rate_pct_per_week"] > 0:
            pts += [f"Déficit moyen d'environ {_r(train['deficit_kcal'], 10)} kcal par jour, soit {str(train['rate_pct_per_week']).replace('.', ',')} % du poids par semaine.",
                    "Un déficit modéré protège le muscle : au-delà de 500 kcal par jour, la musculation ne fait en moyenne plus gagner de masse maigre."]
        add("Énergie", pts, ["N1", "N4", "N13"], ["STR-014", "NUT-005", "NUT-007", "NUT-001"])
        add("Protéines", [f"{train['protein_g']} g par jour, en 4 prises de {_r(0.4 * kg)} à {_r(0.55 * kg)} g environ.",
                          "Le total de la journée compte plus que l'heure exacte.",
                          "Variez les sources : volaille, poisson, œufs, laitages, soja, légumes secs."], ["N2", "N14"], ["NUT-009", "NUT-021", "NUT-022", "NUT-023"])
        add("Glucides", [f"Environ {train['carbs_g']} g les jours d'entraînement et {rest['carbs_g']} g les jours de repos.",
                         "Placez la plus grosse part de féculents aux repas proches de la séance.",
                         "Pour une séance de musculation d'une heure ou moins, inutile de se charger en glucides si vous avez mangé dans la journée."], ["N3", "N15"], ["NUT-012", "NUT-024"])
        add("Lipides", [f"Environ {train['fat_g']} g par jour, jamais beaucoup moins : huile d'olive et de colza, noix, poisson gras."], ["N3"], ["NUT-007"], ("mangerbouger",))
    add("Légumes, fruits et fibres", ["Au moins 5 portions de fruits et légumes par jour, avec des légumes au déjeuner et au dîner.",
        "25 à 30 g de fibres par jour : céréales complètes, légumes secs au moins deux fois par semaine.",
                                      "Poisson deux fois par semaine, dont un gras. Une petite poignée de noix ou d'amandes non salées par jour.",
                                          "Les aliments peu denses en énergie rassasient davantage pour moins de calories."],
        ["N8", "N16"], ["NUT-015", "NUT-025"], ("mangerbouger",))
    add("Hydratation", [f"{_r(5 * kg, 50)} à {_r(10 * kg, 50)} ml dans les 2 à 4 h qui précèdent la séance.",
        "Pendant l'effort, buvez à votre soif : ne buvez pas plus que ce que vous perdez.", "Des urines jaune pâle sont un bon repère."],
        ["N15"], ["NUT-012", "NUT-013", "NUT-014"])
    add("Autour des séances", ["Avant : une collation digeste 1 à 2 h avant suffit, pauvre en graisses et en fibres si vous êtes sensible.",
        f"Après : un repas normal avec environ {_r(0.3 * kg)} g de protéines ou plus dans les 2 h.",
                               "Sortie longue de plus d'1 h 30 : 30 à 60 g de glucides par heure, à tester à l'entraînement."], ["N15"], ["NUT-011", "NUT-012", "NUT-021"])
    add("À limiter", ["Produits ultra-transformés, boissons sucrées, charcuterie, aliments très salés.",
        "Alcool : au plus 2 verres par jour, pas tous les jours, 10 par semaine au maximum ; le moins est le mieux, surtout après une séance."],
        ["N8", "N16"], ["NUT-016", "NUT-017", "NUT-026"], ("mangerbouger", "alcool"))
    add("Sommeil", ["Visez 7 à 9 h selon votre besoin. En restriction calorique, dormir trop peu fait perdre plus de muscle et moins de graisse."], ["N16"], ["NUT-027", "REC-007"])
    add("Compléments", ["Aucun n'est indispensable : l'alimentation d'abord.",
        "Ceux dont l'effet est bien établi sont peu nombreux, dont la créatine (force, masse maigre) et la caféine (performance, à éviter tard dans la journée).",
                        "Demandez l'avis d'un médecin ou d'un pharmacien avant d'en prendre, surtout en cas de maladie ou de traitement."], ["N16"], ["NUT-028", "NUT-029", "NUT-030"])
    if not p.blocked_reason:
        add("Suivi et ajustement", ["Pesez-vous 2 à 3 fois par semaine, le matin, et regardez la tendance sur 3 semaines.",
            "Perte trop lente pendant 3 semaines : retirez 100 à 150 kcal par jour. Plus de 1 % par semaine : ajoutez 150 kcal.",
                                    "Fatigue qui dure, blessures à répétition, baisse de forme ou de libido : mangez plus et consultez, ce sont des signes possibles de manque d'énergie."],
            ["N4", "N5", "N16"], ["NUT-020", "NUT-031", "NUT-032"])
    return out


def week_plan(p: eng.NutritionProfile, facts: dict[str, Any], sessions: list[dict[str, Any]], prefs: dict[str, Any], monday: date) -> dict[str, Any]:
    train, rest = eng.targets(p, "training"), eng.targets(p, "rest")
    out: dict[str, Any] = {"week": monday.isoformat(), "weight_kg": p.weight_kg, "target_kg": p.target_kg, "guidelines": guidelines(p, train, rest), "days": [], "shopping": [],
        "reason": None, "warning": None,
                           "targets": None if p.blocked_reason else {"training": train, "rest": rest}, "rules": ["N13", "N14", "N15", "N16"]}
    if p.blocked_reason:
        out["reason"] = p.blocked_reason
        return out
    banned, unknown = excluded_tags(facts)
    if unknown:
        out["reason"] = f"Régime ou allergie non reconnu ({', '.join(unknown)}) : aucun menu n'est proposé, par sécurité. Les repères ci-dessous restent valables."
        return out
    mains = _allowed(MAINS, banned)
    if len(mains) < len(MAINS):
        mains += _allowed(MORE_MAINS, banned)
    pools = {"petit-déjeuner": _allowed(BREAKFASTS[:3], banned) or _allowed(BREAKFASTS, banned), "collation": _allowed(SNACKS[:2], banned) or _allowed(SNACKS, banned)}
    week_no = monday.toordinal() // 7
    for i in range(7):
        day = monday + timedelta(days=i)
        todays = [s for s in sessions if s["day"] == day and s["status"] != "skipped"]
        main = max(todays, key=lambda s: s["duration_min"], default=None)
        at = start_of(main, prefs) if main else None
        load = "training" if any(s["duration_min"] >= TRAINING_MIN for s in todays) else "rest"
        picks = {slot: pool[(i + week_no) % len(pool)] for slot, pool in pools.items() if pool}
        if mains:
            j = (i + week_no * 3) % len(mains)
            picks["déjeuner"], picks["dîner"] = mains[j], mains[(j + max(len(mains) // 2, 1)) % len(mains)]
        tg = train if load == "training" else rest
        out["days"].append({"day": day.isoformat(), "load": load, "session": main["title"] if main else None, "time": f"{at:%H:%M}" if at else None,
                            "target": {k: tg[k] for k in ("kcal", "protein_g", "carbs_g", "fat_g")},
                            **_day(tg, picks, at.hour + at.minute / 60 if at else None, main["duration_min"] if main else 0, p.weight_kg)})
    out["shopping"] = shopping(out["days"])
    if any(d["totals"]["protein_g"] < PROTEIN_WARN * d["target"]["protein_g"] for d in out["days"]):
        out["warning"] = "Avec vos exclusions, certains jours restent sous la cible de protéines : ajoutez une portion d'un aliment protéiné que vous tolérez."
    return out
