"""Séances de musculation : structure fondée sur des bonnes pratiques (docs/rules.md M1 à M7) et choix d'exercices de référence.

Principes :
- chaque groupe musculaire du haut du corps est travaillé 2 fois par semaine (haut A et haut B) quand 3 séances sont possibles ;
- les mouvements polyarticulaires viennent en premier, les isolations ensuite, le gainage en fin de séance ;
- tirages et poussées sont équilibrés (au moins autant de tirage que de poussée, épaules protégées par le travail des deltoïdes arrière) ;
- les jambes restent en entretien pour ne pas gêner la course (une séance, force plutôt qu'épuisement) ;
- les exercices sont choisis dans une liste ordonnée de mouvements de référence, avec repli selon le matériel et les blessures.
"""
from dataclasses import dataclass
from typing import Any

from app.repo import Repo

# mouvement -> (muscle principal, consigne d'exécution)
PATTERNS: dict[str, tuple[str, str]] = {
    "h_press": ("chest", "Omoplates serrées, pieds ancrés, descente contrôlée (2 s), poussez sans verrouiller brutalement."),
    "incline_press": ("chest", "Banc incliné à 30 degrés environ, coudes à 45 degrés du buste, amplitude complète."),
    "v_press": ("shoulders", "Gainez le tronc et les fessiers, poussez la charge au-dessus de la tête sans cambrer le bas du dos."),
    "v_pull": ("lats", "Initiez le mouvement par les omoplates, tirez les coudes vers les hanches, descente lente."),
    "h_pull": ("middle back", "Buste stable, tirez les coudes en arrière, serrez les omoplates en fin de mouvement."),
    "lateral": ("shoulders", "Légère inclinaison avant, montez les coudes jusqu'à l'horizontale, descente contrôlée."),
    "rear_delt": ("shoulders", "Buste penché, coudes légèrement fléchis, écartez en pensant à ouvrir les omoplates."),
    "triceps": ("triceps", "Coudes immobiles le long du corps, extension complète, retour lent."),
    "biceps": ("biceps", "Coudes fixes, pas d'élan, contrôlez la descente."),
    "squat": ("quadriceps", "Pieds ancrés, genoux dans l'axe des pieds, descendez en gardant le buste gainé, poussez dans le sol."),
    "hinge": ("hamstrings", "Dos neutre, hanches vers l'arrière, jambes presque tendues, ressentez l'étirement des ischio-jambiers."),
    "single_leg": ("glutes", "Buste droit, genou avant dans l'axe, poussée dans le talon, contrôle à la descente."),
    "calves": ("calves", "Amplitude complète, pause d'une seconde en bas et en haut."),
    "core": ("abdominals", "Respiration régulière, bas du dos stable, qualité avant durée."),
}

# Pour chaque mouvement : exercices de référence par ordre de préférence, avec le matériel exigé.
# `load` indique l'exercice de référence du record correspondant (charge de départ calculable).
CANDIDATES: dict[str, list[dict[str, Any]]] = {
    "h_press": [{"n": "Bench Press", "eq": ["barbell", "bench"], "load": "bench"}, {"n": "Dumbbell Bench Press", "eq": ["dumbbell", "bench"]},
                {"n": "Machine Bench Press", "eq": ["machine"]}, {"n": "Push-Up", "eq": []}, {"n": "Pushups", "eq": []}],
    "incline_press": [{"n": "Incline Dumbbell Press", "eq": ["dumbbell", "bench"]}, {"n": "Barbell Incline Bench Press - Medium Grip", "eq": ["barbell", "bench"]},
                      {"n": "Incline Push-Up", "eq": []}, {"n": "Push-Up", "eq": []}],
    "v_press": [{"n": "Standing Military Press", "eq": ["barbell"], "load": "ohp"}, {"n": "Barbell Shoulder Press", "eq": ["barbell"], "load": "ohp"},
                {"n": "Dumbbell Shoulder Press", "eq": ["dumbbell"]}, {"n": "Arnold Shoulder Press", "eq": ["dumbbell"]},
                {"n": "Cable Shoulder Press", "eq": ["cable"]}, {"n": "Handstand Push-Ups", "eq": []}],
    "v_pull": [{"n": "Pull-ups", "eq": ["pull-up bar"], "reps": "pullups"}, {"n": "Chin Up", "eq": ["pull-up bar"]}, {"n": "Wide-Grip Lat Pulldown", "eq": ["cable"]},
               {"n": "Machine Lat Pulldown", "eq": ["machine"]}, {"n": "Assisted Pull-Up", "eq": ["bands"]}, {"n": "Inverted Row", "eq": []}],
    "h_pull": [{"n": "Seated Cable Row", "eq": ["cable"]}, {"n": "Bent Over Barbell Row", "eq": ["barbell"], "load": "row"},
               {"n": "One-Arm Dumbbell Row", "eq": ["dumbbell"]}, {"n": "Inverted Row", "eq": []}],
    "lateral": [{"n": "Side Lateral Raise", "eq": ["dumbbell"]}, {"n": "Lateral Raises", "eq": ["dumbbell"]}, {"n": "Machine Lateral Raise", "eq": ["machine"]}],
    "rear_delt": [{"n": "Reverse Flyes", "eq": ["dumbbell"]}, {"n": "Reverse Fly Standing", "eq": ["dumbbell"]}, {"n": "Incline Bench Reverse Fly", "eq": ["dumbbell", "bench"]},
                  {"n": "Face pulls with yellow/green band", "eq": ["bands"]}],
    "triceps": [{"n": "Triceps Pushdown", "eq": ["cable"]}, {"n": "Dips", "eq": []}, {"n": "Bench Dips", "eq": ["bench"]}, {"n": "Push-Up", "eq": []}],
    "biceps": [{"n": "Dumbbell Bicep Curl", "eq": ["dumbbell"]}, {"n": "Hammer Curls", "eq": ["dumbbell"]}, {"n": "Barbell Curl", "eq": ["barbell"]}],
    "squat": [{"n": "Barbell Full Squat", "eq": ["barbell"], "load": "squat"}, {"n": "Goblet Squat", "eq": ["dumbbell"]}, {"n": "Leg Press", "eq": ["machine"], "load": "legpress"},
              {"n": "Bodyweight Squat", "eq": []}],
    "hinge": [{"n": "Romanian Deadlift", "eq": ["barbell"]}, {"n": "Dumbbell Romanian Deadlift", "eq": ["dumbbell"]}, {"n": "Glute Bridge", "eq": []}],
    "single_leg": [{"n": "Dumbbell Split Squat", "eq": ["dumbbell"]}, {"n": "Dumbbell Step Ups", "eq": ["dumbbell"]}, {"n": "Split Squats", "eq": []},
                   {"n": "Reverse lunges", "eq": []}, {"n": "Single Leg Glute Bridge", "eq": []}],
    "calves": [{"n": "Standing Calf Raises", "eq": []}, {"n": "Dumbbell Calf Raise", "eq": ["dumbbell"]}, {"n": "Seated Calf Raise", "eq": ["machine"]}],
    "core": [{"n": "Dead bug", "eq": []}, {"n": "Plank", "eq": []}, {"n": "Bird dog", "eq": []}, {"n": "Hanging Leg Raise", "eq": ["pull-up bar"]}],
}

# Exercices écartés selon les zones douloureuses déclarées (S2), par fragments de nom
AVOID = {"genou": ["lunge", "jump", "split squat", "step up", "full squat"], "épaule": ["military", "overhead", "shoulder press", "dips", "handstand", "upright"],
         "dos": ["deadlift", "bent over", "good morning"], "cheville": ["jump", "calf raise"], "hanche": ["deep", "sumo"], "coude": ["dips", "skull", "lying triceps", "preacher", "close-grip", "bench dips", "pushdown", "curl", "push-up", "pushups"], "poignet": ["wrist", "barbell curl"],
         "tendon d'Achille": ["jump", "calf raise"]}
GEAR = {"haltères": ["dumbbell"], "barre et rack": ["barbell", "bench"], "kettlebells": ["kettlebell"], "élastiques": ["bands"], "poids de corps": []}
EXTRA = {"dumbbell": ["bench"]}  # un banc accompagne en général des haltères de salle


@dataclass(frozen=True)
class Slot:
    pattern: str
    role: str  # compound | accessory | core
    base: int  # séries en début de bloc
    top: int  # séries en fin de montée du bloc (progression de volume, M1)
    reps: tuple[str, ...]  # fourchette de répétitions par semaine du bloc : on alourdit au fil des semaines
    technique: str = ""


def _s(pattern: str, role: str, base: int, top: int, reps: str | tuple[str, ...], technique: str = "") -> Slot:
    return Slot(pattern, role, base, top, (reps,) if isinstance(reps, str) else tuple(reps), technique)


# M22 : durée d'une séance, série par série (minutes) ; les exercices d'une paire s'enchaînent quand le temps manque.
WARMUP_MIN, SETUP_MIN, SET_MIN = 6.0, 1.0, 0.7  # échauffement spécifique, installation par exercice, durée d'une série
REST_MIN = {"compound": 2.25, "accessory": 1.25, "core": 0.75}
PAIR_REST_MIN = 1.5  # repos après les deux exercices d'une paire
PAIR_REST = "1 min 30 après les deux exercices"
# Paires de muscles différents ; le premier mouvement de la séance n'est jamais apparié (la force y passe avant le temps gagné).
PAIRS: dict[str, list[tuple[str, str]]] = {"upper_a": [("v_pull", "v_press"), ("lateral", "triceps")], "upper_b": [("incline_press", "h_pull"), ("biceps", "triceps"), ("rear_delt", "core")],
                                           "lower": [("single_leg", "calves")], "full": [("h_press", "h_pull"), ("v_press", "core")]}
MIN_PAIRED = 2  # une paire réduite à un seul exercice redevient une série classique

LAST_SET = "Dernière série : poussez jusqu'à 0-1 répétition en réserve."
# Séances types : mouvement principal plus lourd et plus volumineux, secondaires intermédiaires, accessoires plus longs ; les fourchettes de
# répétitions s'alourdissent d'une semaine à l'autre du bloc, puis la semaine allégée repart facile.
TEMPLATES: dict[str, list[Slot]] = {
    "upper_a": [_s("h_press", "compound", 4, 5, ("8-10", "6-8", "5-6"), "Série lourde en premier, puis séries un peu plus légères (−5 à −10 %)."),
                _s("v_pull", "compound", 3, 4, ("8-12", "6-10", "6-8")), _s("v_press", "compound", 3, 4, ("8-10", "6-8", "6-8")),
                _s("h_pull", "compound", 3, 4, ("10-12", "8-10", "6-8")), _s("lateral", "accessory", 3, 5, ("15-20", "12-15", "12-15"), LAST_SET),
                _s("triceps", "accessory", 2, 3, ("12-15", "10-15", "10-12"), LAST_SET), _s("core", "core", 2, 3, "30-45 s")],
    "upper_b": [_s("v_pull", "compound", 4, 5, ("8-12", "6-10", "5-8"), "Série lourde en premier, puis séries un peu plus légères (−5 à −10 %)."),
                _s("incline_press", "compound", 4, 5, ("8-12", "6-10", "6-8")), _s("h_pull", "compound", 3, 4, ("10-12", "8-10", "8-10")),
                _s("rear_delt", "accessory", 3, 4, ("15-20", "12-20", "12-15"), LAST_SET),
                _s("biceps", "accessory", 2, 3, ("12-15", "10-12", "8-12"), LAST_SET),
                _s("triceps", "accessory", 2, 3, ("12-15", "10-15", "10-12"), LAST_SET),
                _s("core", "core", 2, 3, "30-45 s")],
    "lower": [_s("squat", "compound", 3, 4, ("6-8", "5-6", "4-6"), "Charge lourde, descente contrôlée, aucune série à l'échec."),
              _s("hinge", "compound", 4, 4, ("8", "6-8", "5-6")), _s("single_leg", "accessory", 3, 3, ("10-12", "8-10", "8-10")),
              _s("calves", "accessory", 4, 4, ("12-15", "10-15", "10-12"), LAST_SET), _s("core", "core", 2, 3, "30-45 s")],
    "full": [_s("squat", "compound", 3, 4, ("6-8", "5-6", "4-6")), _s("h_press", "compound", 4, 5, ("8-10", "6-8", "5-6")),
             _s("h_pull", "compound", 3, 4, ("10-12", "8-10", "6-8")), _s("hinge", "compound", 2, 3, ("8", "6-8", "5-6")),
             _s("v_press", "accessory", 2, 3, ("10-12", "8-10", "8-10"), LAST_SET), _s("core", "core", 2, 3, "30-45 s")],
}
TITLES = {"upper_a": "Haut du corps A", "upper_b": "Haut du corps B", "lower": "Jambes et gainage", "full": "Corps entier"}
KIND = {"upper_a": "strength_upper", "upper_b": "strength_upper", "lower": "strength_lower", "full": "strength_full"}

# Intensité par semaine du bloc : on se rapproche de l'échec, puis semaine allégée très facile. Équivalence RIR -> RPE.
RIR_COMPOUND = ["2-3", "2", "1-2"]
RIR_ACCESSORY = ["2-3", "1-2", "0-2"]
RPE = {"3": "7", "2-3": "7-8", "2": "8", "1-2": "8-9", "0-2": "8-10", "4": "6"}
REST = {"compound": "2 à 3 min", "accessory": "1 à 1 min 30", "core": "45 s"}
WHY = {
    "h_press": "Mouvement de base pour les pectoraux, l'avant des épaules et les triceps : c'est lui qui porte la progression de charge.",
    "incline_press": "L'inclinaison cible le haut des pectoraux, important pour un haut du corps dessiné.",
    "v_press": "Construit les épaules et la force de poussée au-dessus de la tête.",
    "v_pull": "Dos large et biceps : l'équilibre indispensable face aux exercices de poussée.",
    "h_pull": "Épaisseur du dos et stabilité des omoplates, qui protègent les épaules.",
    "lateral": "Largeur d'épaules : le deltoïde latéral répond bien à un volume élevé et des répétitions plus longues.",
    "rear_delt": "Deltoïdes arrière et omoplates : posture et santé de l'épaule, souvent sous-travaillés.",
    "triceps": "Les triceps font les deux tiers du volume du bras ; ils sont déjà sollicités par les développés.",
    "biceps": "Complément d'isolation après les tirages, volume modéré.",
    "squat": "Force des jambes, conservée à volume d'entretien pour ne pas gêner la course.",
    "hinge": "Chaîne postérieure (ischio-jambiers, fessiers, dos) : protège le dos et améliore la foulée.",
    "single_leg": "Stabilité et équilibre unilatéral, utile en trail.",
    "calves": "Mollets et tendon d'Achille : prévention des blessures en course.",
    "core": "Tronc gainé pour transmettre la force et protéger le dos.",
}


def _rir(role: str, build: int, deload: bool) -> str:
    if deload:
        return "4"
    if role == "core":
        return ""
    table = RIR_COMPOUND if role == "compound" else RIR_ACCESSORY
    return table[min(build, len(table) - 1)]


def session_plan(variant: str, maintenance: bool, build: int = 0, n_build: int = 3, deload: bool = False, block: int = 1) -> list[dict[str, Any]]:
    """Créneaux d'une séance. `build` : rang de la semaine de montée dans le bloc (0, 1, 2) ; `deload` : semaine allégée.

    Séries : de `base` à `top` au fil des semaines de montée ; −1 en semaine allégée (intensité réduite) ; en entretien (sèche, course proche)
    les jambes perdent une série mais gardent des charges lourdes (M2). `block` : à partir du 2e bloc, les mouvements clés démarrent
    une série plus haut que le bloc précédent (surcharge d'un bloc à l'autre, M8).
    """
    out = []
    for sl in TEMPLATES[variant]:
        frac = build / max(n_build - 1, 1)
        base = min(sl.base + (1 if block >= 2 and sl.role == "compound" else 0), sl.top)
        sets = base + round((sl.top - base) * min(frac, 1.0))
        if deload:
            sets = max(2, sl.base - 1)
        if maintenance and variant == "lower" and sl.role != "core":
            sets = max(2, sets - 1)
        muscle, cue = PATTERNS[sl.pattern]
        rir = _rir(sl.role, build, deload)
        reps = sl.reps[min(1 if deload else build, len(sl.reps) - 1)]
        out.append({"pattern": sl.pattern, "muscle": muscle, "role": sl.role, "sets": str(sets), "reps": reps, "rir": rir,
                    "rpe": RPE.get(rir, ""), "rest": REST[sl.role], "cue": cue, "why": WHY[sl.pattern], "technique": sl.technique})
    return out


def estimate_minutes(slots: list[dict[str, Any]]) -> float:
    """M22 : durée estimée d'une séance d'après ses séries, ses repos et ses paires."""
    groups: dict[str, list[dict[str, Any]]] = {}
    total = WARMUP_MIN
    for sl in slots:
        if sl.get("pair"):
            groups.setdefault(sl["pair"], []).append(sl)
        else:
            groups[f"_{len(groups)}"] = [sl]
    for g in groups.values():
        total += SETUP_MIN * len(g)
        sets = [int(sl["sets"]) for sl in g]
        if len(g) >= MIN_PAIRED:
            total += SET_MIN * sum(sets) + PAIR_REST_MIN * max(sets)
        else:
            total += sets[0] * (SET_MIN + REST_MIN[g[0]["role"]])
    return total


def _pair_up(slots: list[dict[str, Any]], variant: str) -> None:
    by = {sl["pattern"]: sl for sl in slots}
    for i, (a, b) in enumerate(PAIRS.get(variant, []), 1):
        if a in by and b in by and by[a] is not slots[0] and by[b] is not slots[0]:
            for sl in (by[a], by[b]):
                sl["pair"], sl["rest"] = str(i), PAIR_REST


def unpair_singles(slots: list[dict[str, Any]]) -> None:
    """Un exercice dont le partenaire a été retiré reprend son repos habituel."""
    count: dict[str, int] = {}
    for sl in slots:
        if sl.get("pair"):
            count[sl["pair"]] = count.get(sl["pair"], 0) + 1
    for sl in slots:
        if sl.get("pair") and count[sl["pair"]] < MIN_PAIRED:
            del sl["pair"]
            sl["rest"] = REST[sl["role"]]


def fit(slots: list[dict[str, Any]], variant: str, limit: float, ratio: float = 1.0) -> tuple[list[dict[str, Any]], bool]:
    """M22 : fait tenir la séance dans `limit` minutes. On gagne d'abord du temps (paires), puis on retire des séries, et un exercice en dernier recours.

    Retourne (créneaux, séries ou exercices retirés ?). Au moins 2 séries par exercice et 2 exercices."""
    def over() -> bool:
        return estimate_minutes(slots) * ratio > limit

    if not over():
        return slots, False
    _pair_up(slots, variant)
    trimmed = False
    while over():
        trimmed = True
        extra = [sl for sl in slots if sl["role"] != "compound" and int(sl["sets"]) > 2]
        heavy = [sl for sl in slots[1:] if sl["role"] == "compound" and int(sl["sets"]) > 3]
        core = [sl for sl in slots if sl["role"] == "core"]
        if variant.startswith("upper") and core:  # le gainage reste dans la séance de jambes
            slots.remove(core[0])
        elif extra or heavy:
            pick = max(extra or heavy, key=lambda sl: (int(sl["sets"]), slots.index(sl)))
            pick["sets"] = str(int(pick["sets"]) - 1)
        elif int(slots[0]["sets"]) > 3:
            slots[0]["sets"] = str(int(slots[0]["sets"]) - 1)
        elif any(int(sl["sets"]) > 2 for sl in slots[1:]):
            pick = max(slots[1:], key=lambda sl: (int(sl["sets"]), slots.index(sl)))
            pick["sets"] = str(int(pick["sets"]) - 1)
        elif len(slots) > 2:
            slots.remove(next((sl for r in ("accessory", "core") for sl in reversed(slots) if sl["role"] == r), slots[-1]))
        else:
            break
        unpair_singles(slots)
    return slots, trimmed


def allowed_equipment(facts: dict[str, Any]) -> set[str] | None:
    """None = salle complète (tout matériel). Sinon l'ensemble du matériel canonique disponible."""
    chosen = facts.get("constraints.equipment") or []
    if not chosen or "salle complète" in chosen:
        return None
    have: set[str] = set()
    for c in chosen:
        have |= set(GEAR.get(c, []))
    if "dumbbell" in have:
        have |= set(EXTRA["dumbbell"])
    return have


def start_load(movement: str | None, facts: dict[str, Any], slot: dict[str, Any]) -> float | None:
    """Charge de départ conseillée (kg) depuis le record ou le niveau actuel : estimation Epley, 2 répétitions en réserve."""
    if not movement:
        return None
    b = facts.get(f"bench.{movement}") or {}
    ref = b.get("now")
    est = facts.get(f"estimate.bench.{movement}")  # C15 : e1RM récent tiré des séances saisies, passe avant le record
    if ref and ref.get("weight"):
        e1rm = ref["weight"] * (1 + (ref.get("reps") or 1) / 30)
    elif isinstance(est, dict) and est.get("e1rm"):
        e1rm = est["e1rm"]
    else:
        ref = b.get("pr") and {**b["pr"], "weight": b["pr"].get("weight", 0) * 0.9}
        if not ref or not ref.get("weight"):
            return None
        e1rm = ref["weight"] * (1 + (ref.get("reps") or 1) / 30)
    top = int(str(slot["reps"]).split("-")[-1])
    w = e1rm / (1 + (top + 2) / 30)
    return round(w / 2.5) * 2.5


def light_load(kg: float, factor: float) -> float:
    return max(round(kg * factor / 2.5) * 2.5, 2.5)


def next_target(reps: str, sets: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Objectif de la prochaine séance (double progression) depuis les séries de la dernière fois : on monte les répétitions
    jusqu'au haut de la fourchette sur toutes les séries à la charge de travail, puis on ajoute 2,5 kg."""
    done = [(x.get("kg"), int(x["reps"])) for x in sets if isinstance(x.get("reps"), int | float) and x["reps"] > 0]
    if not done:
        return None
    try:
        top = int(str(reps).split("-")[-1])
    except ValueError:
        return None
    loads = [k for k, _ in done if k]
    if not loads:
        low = min(r for _, r in done)
        return {"kg": None, "reps": top if low >= top else low + 1, "text": (f"Toutes les séries ont atteint {top} répétitions : ajoutez du lest ou une variante plus dure.")
                if low >= top else f"Visez {min(top, low + 1)} répétitions à chaque série."}
    work = max(set(loads), key=lambda k: (loads.count(k), -k))  # charge la plus utilisée (la plus légère en cas d'égalité)
    at_work = [r for k, r in done if k == work]
    if all(r >= top for r in at_work):
        kg = work + 2.5
        return {"kg": kg, "reps": None, "text": f"Séries complètes à {_fmt(work)} kg : passez à {_fmt(kg)} kg."}
    return {"kg": work, "reps": min(top, min(at_work) + 1), "text": f"Gardez {_fmt(work)} kg et visez {min(top, min(at_work) + 1)} répétitions à chaque série."}


def lift_trends(done: list[dict[str, Any]], limit: int = 4) -> dict[str, list[dict[str, Any]]]:
    """Tendance de force par exercice : charge max et 1RM estimé (Epley) des dernières séances terminées, de la plus ancienne à la plus récente."""
    out: dict[str, list[dict[str, Any]]] = {}
    for s in sorted((x for x in done if x["status"] == "done"), key=lambda x: x["day"]):
        for e in (s.get("logged") or {}).get("exercises") or []:
            best = max(((x["kg"], x["reps"]) for x in e.get("sets", []) if isinstance(x.get("kg"), int | float) and x["kg"] > 0
                        and isinstance(x.get("reps"), int | float) and x["reps"] > 0), key=lambda t: t[0] * (1 + t[1] / 30), default=None)
            if best:
                out.setdefault(e["name"], []).append({"jour": s["day"].isoformat(), "kg": best[0], "reps": best[1],
                                                      "e1rm": round(best[0] * (1 + best[1] / 30), 1)})
    return {k: v[-limit:] for k, v in out.items()}


def _fmt(kg: float) -> str:
    return str(int(kg)) if float(kg).is_integer() else str(kg).replace(".", ",")


def annotate_history(sessions: list[dict[str, Any]], past: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ajoute à chaque créneau `last` (dernière performance connue) et `target` (objectif conseillé), d'après les séances terminées.
    Retourne des copies : les lignes du dépôt ne sont pas modifiées."""
    done = sorted((s for s in past if s["status"] == "done" and (s.get("logged") or {}).get("exercises")), key=lambda s: s["day"], reverse=True)
    out = []
    for s in sessions:
        slots = (s.get("details") or {}).get("slots")
        if not slots:
            out.append(s)
            continue
        new = []
        for slot in slots:
            name = (slot.get("exercise") or {}).get("name")
            found = None
            for d in done if name and slot.get("role") != "core" else []:
                if d["id"] == s["id"] or d["day"] > s["day"]:
                    continue
                found = next((e for e in d["logged"]["exercises"] if e.get("name") == name
                              and any(isinstance(x.get("reps"), int | float) and x["reps"] > 0 for x in e.get("sets", []))), None)
                if found:
                    found = {"day": d["day"].isoformat(), "sets": [{"kg": x.get("kg"), "reps": x.get("reps")} for x in found["sets"]]}
                    break
            target = next_target(slot["reps"], found["sets"]) if found else None
            if target and slot.get("light") and target["kg"]:  # G22 : en reprise, on ne vise pas la progression
                kg = light_load(target["kg"], slot["light"])
                target = {"kg": kg, "reps": None, "text": f"Reprise : environ {_fmt(kg)} kg, sans forcer."}
            new.append({**slot, "last": found, "target": target} if found else slot)
        out.append({**s, "details": {**s["details"], "slots": new}})
    return out


def resolve(repo: Repo, slots: list[dict[str, Any]], facts: dict[str, Any]) -> list[dict[str, Any]]:
    have = allowed_equipment(facts)
    avoid = [w for inj in (facts.get("history.injuries") or []) for w in AVOID.get(inj, [])]
    # exercices précis à écarter (ex. « pull-up » quand seules les tractions gênent le coude), sans écarter toute la zone : fait `history.avoid_exercises`
    avoid += [w.strip().lower() for w in (facts.get("history.avoid_exercises") or []) if isinstance(w, str) and w.strip()]
    used: set[int] = set()
    out = []
    for slot in slots:
        item = dict(slot)
        for cand in CANDIDATES[slot["pattern"]]:
            if have is not None and not set(cand["eq"]) <= have:
                continue
            if any(a in cand["n"].lower() for a in avoid):
                continue
            rows, _ = repo.search_exercises(cand["n"], None, None, None, 80, 0)
            ex = next((e for e in rows if e.id not in used and cand["n"].lower() in {(e.name_en or "").lower(), e.name.lower()}), None)
            if not ex:
                continue
            used.add(ex.id)
            main = next((m for m in ex.media if m.kind == "image"), None)
            item["exercise"] = {"id": ex.id, "name": ex.name, "thumb": main.id if main else None}
            if cand.get("load"):
                item["movement"] = cand["load"]  # id de « Mes performances » : relie les charges saisies au niveau estimé (C15)
            kg = start_load(cand.get("load"), facts, slot)
            if kg:
                item["suggested_kg"] = light_load(kg, slot["light"]) if slot.get("light") else kg
            break
        if "exercise" not in item and avoid and slot["pattern"] in ("triceps", "biceps"):
            continue  # zone douloureuse déclarée : pas d'isolation du bras plutôt qu'un exercice qui charge la zone
        out.append(item)
    unpair_singles(out)
    for item in out:  # nom de l'exercice à enchaîner, affiché dans la séance
        mate = next((o for o in out if o is not item and item.get("pair") and o.get("pair") == item["pair"]), None)
        if mate:
            item["pair_with"] = (mate.get("exercise") or {}).get("name") or mate["pattern"]
    return out
