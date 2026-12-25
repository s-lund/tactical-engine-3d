"""Traits a creature has only while a spell's status lasts (TKT-116).

Spell Descriptions -> Heroes' Feast (p. 140) and True Seeing (p. 171),
rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE. A ledger on the unit
records what the spell added, so ending it never removes a creature's own trait.
"""
from __future__ import annotations

from models import Unit

LEDGER = "spell_granted_traits"
FEAST = "heroes_feast"
GLOBE = "freezing_sphere_globe"
GLOBE_ROUNDS = 10  # "After 1 minute, if the globe hasn't already shattered, it explodes."

GRANTS: dict[str, dict[str, tuple[str, ...]]] = {
    FEAST: {
        "damage_resistances": ("poison",),
        "condition_immunities": ("frightened", "poisoned"),
    },
    # Sight rules read "truesight"; "truesight_120" keeps the printed range on the sheet.
    "true_seeing": {"senses": ("truesight", "truesight_120")},
}


def sync_spell_traits(unit: Unit, conditions: set[str]) -> None:
    """Add or withdraw granted traits to match the statuses in `conditions`."""
    ledger = unit.spell_modifiers.get(LEDGER)
    if not ledger and not conditions & GRANTS.keys():
        return
    ledger = {spell: {field: list(values) for field, values in added.items()}
              for spell, added in (ledger or {}).items()}
    for spell, grants in GRANTS.items():
        if spell in conditions:
            added = ledger.setdefault(spell, {})
            for field, values in grants.items():
                owned = getattr(unit, field)
                for value in values:
                    if value not in owned:
                        setattr(unit, field, owned := [*owned, value])
                        if value not in added.setdefault(field, []):
                            added[field].append(value)
        else:
            for field, values in ledger.pop(spell, {}).items():
                setattr(unit, field, [v for v in getattr(unit, field) if v not in values])
    if ledger:
        unit.spell_modifiers[LEDGER] = ledger
    else:
        unit.spell_modifiers.pop(LEDGER, None)


def start_feast(unit: Unit, bonus_hp: int, expires_round: int) -> None:
    """Raise the Hit Point maximum; a second feast replaces the first."""
    end_feast_hp(unit)
    unit.hp_max += bonus_hp
    unit.hp += bonus_hp
    unit.spell_modifiers[FEAST] = {"bonus_hp": bonus_hp, "expires_round": expires_round}


def end_feast_hp(unit: Unit) -> None:
    feast = unit.spell_modifiers.pop(FEAST, None)
    if isinstance(feast, dict):
        unit.hp_max = max(1, unit.hp_max - int(feast.get("bonus_hp", 0)))
        unit.hp = min(unit.hp, unit.hp_max)


def feast_expired(unit: Unit, now: int) -> bool:
    feast = unit.spell_modifiers.get(FEAST)
    return isinstance(feast, dict) and int(feast.get("expires_round", 0)) <= now


def age_held_globe(unit: Unit, rounds: int) -> bool:
    """Count down a Freezing Sphere globe kept in hand; True once its minute is up."""
    globe = unit.spell_modifiers.get(GLOBE)
    if not isinstance(globe, dict):
        return False
    left = int(globe.get("rounds_left", GLOBE_ROUNDS)) - rounds
    if left > 0:
        unit.spell_modifiers[GLOBE] = {**globe, "rounds_left": left}
        return False
    unit.spell_modifiers.pop(GLOBE)
    return True
