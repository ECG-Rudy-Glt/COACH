"""Périodisation : position dans le bloc (3+1), phase du cycle vers l'objectif, continuité entre deux générations du plan.

La position est enregistrée dans chaque séance (`details.cycle`) : regénérer le plan reprend le cycle là où il en était
au lieu de repartir de zéro, et le coach IA lit la même information (règles G7, M8).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Any

RETURN_WEEKS = 2  # G22 : semaines de reprise avant le premier bloc, après un arrêt
RETURN_AFTER_DAYS = 28  # G22 : arrêt à partir duquel la reprise s'applique
MAX_GAP_WEEKS = 8  # au-delà d'une pause aussi longue, un nouveau cycle démarre

MACRO = {
    "base": ("Base", "Construire la régularité et le volume, sans chercher la performance."),
    "build": ("Développement", "Le volume et l'intensité montent bloc après bloc vers l'objectif."),
    "peak": ("Pic de forme", "Les dernières semaines fortes avant l'affûtage : volume maximal, séances proches de l'objectif, aucun ajout de charge inutile."),
    "taper": ("Affûtage", "Le volume baisse, l'intensité est conservée : la fatigue part, la forme reste."),
    "race": ("Semaine de l'objectif", "Peu de volume, quelques rappels d'allure, repos et sommeil."),
    "threshold": ("Seuil", "Le volume se stabilise ; des séances à allure seuil installent l'endurance de vitesse."),
    "specific": ("Spécifique", "Séances à l'allure de l'objectif, volume maintenu : la forme se précise avant l'affûtage."),
}

SPECIFIC_WEEKS = 8  # C11 : bloc spécifique avant l'affûtage d'un objectif de performance
THRESHOLD_WEEKS = 12  # C11 : bloc seuil avant le bloc spécifique


def macro_phase(weeks_to_event: int | None) -> str:
    """Phase vers l'objectif daté (semaines pleines avant l'événement) ; sans objectif, la base se poursuit."""
    if weeks_to_event is None:
        return "base"
    if weeks_to_event <= 0:
        return "race"
    if weeks_to_event == 1:
        return "taper"
    if weeks_to_event <= 4:
        return "peak"
    return "build" if weeks_to_event <= 12 else "base"


def target_phase(weeks_to_target: int | None) -> str:
    """Phase vers un objectif de performance lointain (C11) : base, seuil, spécifique, affûtage."""
    if weeks_to_target is None:
        return "base"
    if weeks_to_target <= 0:
        return "race"
    if weeks_to_target == 1:
        return "taper"
    if weeks_to_target <= 1 + SPECIFIC_WEEKS:
        return "specific"
    return "threshold" if weeks_to_target <= 1 + SPECIFIC_WEEKS + THRESHOLD_WEEKS else "base"


@dataclass(frozen=True)
class Cycle:
    anchor: str  # lundi du premier bloc (ISO) : fixe la position pour toutes les générations suivantes
    block_no: int  # 1, 2, 3… : la surcharge se fait aussi d'un bloc à l'autre
    week_in_block: int  # 1..block_len
    block_len: int
    deload: bool
    macro: str
    weeks_to_event: int | None
    weeks_to_target: int | None = None  # objectif de performance (trajectoire) ; None sans objectif de ce type
    target: str | None = None  # date ISO de cet objectif : permet de projeter les phases futures
    intro: bool = False  # semaine de reprise qui précède le premier bloc (G22)

    @property
    def label(self) -> str:
        if self.intro:
            return "Reprise en douceur"
        week = f"Bloc {self.block_no} · semaine {self.week_in_block}/{self.block_len}"
        return week + (" (allégée)" if self.deload else "")

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "label": self.label, "macro_label": MACRO[self.macro][0], "macro_text": MACRO[self.macro][1]}


def cycle_for(monday: date, anchor: date, block_len: int, weeks_to_event: int | None,
              weeks_to_target: int | None = None, target: date | None = None) -> Cycle:
    """Un événement à moins de 12 semaines prime (C9) ; sinon la trajectoire vers l'objectif de performance donne la phase (C11)."""
    idx = max(0, (monday - anchor).days // 7)
    wib = idx % block_len
    event_near = weeks_to_event is not None and weeks_to_event <= 12
    macro = target_phase(weeks_to_target) if (weeks_to_target is not None and not event_near) else macro_phase(weeks_to_event)
    deload = wib == block_len - 1 and macro not in ("taper", "race")  # l'affûtage remplace la semaine allégée
    return Cycle(anchor.isoformat(), idx // block_len + 1, wib + 1, block_len, deload, macro, weeks_to_event,
                 weeks_to_target, target.isoformat() if target else None, monday < anchor)


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def return_anchor(last_done: date | None, monday0: date) -> date | None:
    """G22 : après au moins 4 semaines sans course ni musculation, nouveau cycle dont le premier bloc commence après 2 semaines de reprise.

    None : pas d'arrêt, ou aucun historique (un débutant n'est pas en reprise). Les semaines d'avant l'ancre sont reconnues par `Cycle.intro`.
    """
    if last_done is None or (monday0 - last_done).days < RETURN_AFTER_DAYS:
        return None
    return monday0 + timedelta(weeks=RETURN_WEEKS)


def continue_anchor(existing: list[dict[str, Any]], block_len: int, monday0: date) -> date | None:
    """Ancre du cycle à reprendre d'après les séances déjà planifiées ou faites (None : nouveau cycle).

    Les séances générées avant l'arrivée des cycles n'ont pas d'information : leur première semaine sert d'ancre.
    """
    rows = [r for r in existing if r["day"] < monday0 and (monday0 - r["day"]).days <= MAX_GAP_WEEKS * 7]
    if not rows:
        return None
    marked = [r for r in sorted(rows, key=lambda r: r["day"]) if (r.get("details") or {}).get("cycle")]
    if marked:
        cyc = marked[-1]["details"]["cycle"]
        if cyc.get("block_len") != block_len:
            return None
        return date.fromisoformat(cyc["anchor"])
    return _monday(min(r["day"] for r in rows))


def describe(sessions: list[dict[str, Any]], today: date, has_event: bool | None = None) -> dict[str, Any] | None:
    """Position actuelle et projection des 8 prochaines semaines (pour l'écran et le coach IA).

    Le plan n'est généré qu'une semaine à la fois : le cycle futur est donc projeté depuis l'ancre enregistrée dans les séances,
    pas lu dans des semaines qui n'existent pas encore.
    Un compte à rebours enregistré ne survit ni à sa date (l'événement est passé) ni à l'objectif lui-même (`has_event=False` :
    plus aucun événement actif à venir). Après une pause de plus de MAX_GAP_WEEKS semaines, il n'y a plus de cycle en cours.
    `plan_expire` signale un plan qui n'a plus de séance depuis plus d'une semaine : la position est alors théorique.
    """
    by_week: dict[date, dict[str, Any]] = {}
    for s in sessions:
        cyc = (s.get("details") or {}).get("cycle")
        if cyc:
            by_week.setdefault(_monday(s["day"]), cyc)
    if not by_week:
        return None
    this = _monday(today)
    ref_monday = max((m for m in by_week if m <= this), default=min(by_week))
    if (this - ref_monday).days > MAX_GAP_WEEKS * 7:
        return None  # même règle que continue_anchor : la prochaine génération ouvrira un nouveau cycle
    ref = by_week[ref_monday]
    anchor, length = date.fromisoformat(ref["anchor"]), ref["block_len"]
    wte, wtt = ref.get("weeks_to_event"), ref.get("weeks_to_target")
    if has_event is False:
        wte = None
    tgt = date.fromisoformat(ref["target"]) if ref.get("target") else None

    def left(n: int | None, monday: date) -> int | None:
        if n is None:
            return None
        w = n - (monday - ref_monday).days // 7
        return w if w >= 0 else None  # la semaine de l'objectif est passée : plus de compte à rebours

    def at(i: int) -> dict[str, Any]:
        monday = this + timedelta(weeks=i)
        wt = left(wtt, monday)
        return cycle_for(monday, anchor, length, left(wte, monday), wt, tgt if wt is not None else None).as_dict()

    weeks = [at(i) for i in range(8)]
    upcoming = [{"semaine": (this + timedelta(weeks=i)).isoformat(), "bloc": c["block_no"], "position": f'{c["week_in_block"]}/{c["block_len"]}',
                 "allegee": c["deload"], "phase": c["macro_label"]} for i, c in enumerate(weeks)]
    nxt = next((u["semaine"] for u in upcoming[1:] if u["allegee"]), None)
    last = max(s["day"] for s in sessions)
    out: dict[str, Any] = {"current": weeks[0], "upcoming": upcoming, "next_deload": nxt, "plan_jusqu_au": last.isoformat(), "plan_expire": stale(last, today)}
    return out


def stale(last_planned: date | None, today: date) -> bool:
    """Plus aucune séance (prévue ou faite) depuis plus d'une semaine : le suivi est interrompu."""
    return last_planned is None or last_planned < today - timedelta(days=7)
