"""Druid → Wild Shape and Animals → Wolf, Rat, Black Bear.

rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import CreatureSize, Unit, UnitKind


@dataclass(frozen=True)
class Form:
    id: str
    label: str
    kind: UnitKind
    minimum_level: int
    size: CreatureSize
    scores: tuple[int, int, int]
    armor_class: int
    speed: int
    darkvision: int
    attack: tuple[str, int, int, int, int, str]
    skills: tuple[tuple[str, int], ...]
    climb: int = 0
    swim: int = 0


FORMS = (
    Form("wolf", "Wolf", "wild_shape_wolf", 2, "medium", (14, 15, 12), 12, 40, 60,
         ("Bite", 4, 1, 6, 2, "piercing"), (("perception", 5), ("stealth", 4))),
    Form("rat", "Rat", "wild_shape_rat", 2, "tiny", (2, 11, 9), 10, 20, 30,
         ("Bite", 2, 0, 0, 1, "piercing"), (("perception", 2),), climb=20),
    Form("black_bear", "Black Bear", "wild_shape_black_bear", 4, "medium", (15, 12, 14), 11, 30, 60,
         ("Rend", 4, 1, 6, 2, "slashing"), (("perception", 5),), climb=30, swim=30),
)
FORMS_BY_KIND = {form.kind: form for form in FORMS}


def eligible_forms(level: int) -> tuple[Form, ...]:
    return tuple(form for form in FORMS if form.minimum_level <= level)


def known_forms(unit: Unit) -> tuple[Form, ...]:
    if unit.class_kit != "druid":
        return ()
    known = unit.wild_shape_forms if unit.wild_shape_forms is not None else ["wolf"]
    return tuple(form for form in eligible_forms(unit.class_level) if form.id in known)


def active_form(unit: Unit) -> Form | None:
    return FORMS_BY_KIND.get(unit.kind) if unit.wild_shape_backup else None


def forms_to_learn(unit: Unit, level: int) -> tuple[Form, ...]:
    if unit.class_kit != "druid":
        return ()
    known = known_forms(unit)
    return tuple(form for form in eligible_forms(level) if form not in known)
