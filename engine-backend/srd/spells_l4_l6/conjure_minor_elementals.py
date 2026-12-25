"""Conjure Minor Elementals (Level 4 Conjuration — Druid, Wizard).

Spell Descriptions -> Conjure Minor Elementals, rules/SRD_CC_v5.2.pdf, p. 118.
  - Casting Time: Action
  - Range: Self (15-foot Emanation = 3 five-foot squares)
  - Components: V, S
  - Duration: Concentration, up to 10 minutes (100 rounds)
  - Effect: Until the spell ends, any attack you make deals an extra 2d8 damage
    when you hit a creature in the Emanation. This damage is Acid, Cold, Fire,
    or Lightning (your choice when you make the attack).
    In addition, the ground in the Emanation is Difficult Terrain for your
    enemies.
  - Using a Higher-Level Spell Slot: The damage increases by 1d8 for each spell
    slot level above 4.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import AreaEffect, Unit
from srd.c5_l4_l6_spells import SpellSpec

CONJURE_MINOR_ELEMENTALS_ID = "conjure_minor_elementals"
CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES = 3  # 15-foot Emanation
CONJURE_MINOR_ELEMENTALS_DURATION_ROUNDS = 100  # 10 minutes
CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES: tuple[str, ...] = (
    "acid",
    "cold",
    "fire",
    "lightning",
)

SPELL_SPEC = SpellSpec(
    id=CONJURE_MINOR_ELEMENTALS_ID,
    name="Conjure Minor Elementals",
    level=4,
    school="conjuration",
    srd_page=118,
    casting_time="Action",
    range_feet=0,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=CONJURE_MINOR_ELEMENTALS_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="2d8",
    damage_type="acid/cold/fire/lightning",
    upcast_scaling="+1d8 per slot above 4",
    exploration_consumer=False,
    combat_mode="emanation_buff",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    CONJURE_MINOR_ELEMENTALS_ID: {
        "name": "Conjure Minor Elementals",
        "level": 4,
        "school": "conjuration",
        "classes": ["druid", "wizard"],
    },
}


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build the AbilityDef for Conjure Minor Elementals using the catalog factory."""
    return {
        CONJURE_MINOR_ELEMENTALS_ID: definition(
            id=CONJURE_MINOR_ELEMENTALS_ID,
            label="Conjure Minor Elementals",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=True,
            duration_rounds=CONJURE_MINOR_ELEMENTALS_DURATION_ROUNDS,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=CONJURE_MINOR_ELEMENTALS_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Action. Concentration, 10 min. 15-ft Emanation: your attacks deal "
                "extra 2d8 (+1d8/slot) Acid, Cold, Fire, or Lightning damage on hits "
                "inside the Emanation; ground inside is Difficult Terrain for enemies."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Conjure Minor Elementals into the central ability catalog."""
    abilities.update(build_ability_defs(definition))


def _default_ability_defs() -> tuple[Any, ...]:
    from srd.abilities import AbilityDef

    return tuple(build_ability_defs(AbilityDef).values())


def __getattr__(name: str) -> Any:
    if name == "ABILITY_DEFS":
        defs = _default_ability_defs()
        globals()["ABILITY_DEFS"] = defs
        return defs
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def conjure_minor_elementals_dice_count(slot_level: int) -> int:
    """Extra d8 count per hit: 2d8 at level 4, +1d8 per slot level above 4 (p. 118)."""
    return 2 + max(0, int(slot_level) - 4)


def conjure_minor_elementals_extra_dice(slot_level: int, *, critical: bool = False) -> int:
    """Extra d8 count rolled on a hit (doubled on a critical hit per SRD 5.2)."""
    base = conjure_minor_elementals_dice_count(slot_level)
    return base * 2 if critical else base


def active_conjure_minor_elementals_area(caster: Unit) -> AreaEffect | None:
    """Return the caster's active Conjure Minor Elementals Emanation, if any."""
    if caster.hp <= 0 or caster.dead:
        return None
    if caster.concentrating_ability != CONJURE_MINOR_ELEMENTALS_ID:
        return None
    for area in caster.area_effects:
        if area.ability_id == CONJURE_MINOR_ELEMENTALS_ID:
            return area
    return None


def target_in_conjure_minor_elementals_emanation(caster: Unit, target: Unit) -> bool:
    """True when `target` occupies at least one square inside `caster`'s active Emanation."""
    if target.hp <= 0 or target.dead or target.controller == "scenery":
        return False
    area = active_conjure_minor_elementals_area(caster)
    if area is None:
        return False
    area_cells = {(tile.x, tile.y) for tile in area.tiles}
    return bool(set(target.occupied_cells()) & area_cells)


def conjure_minor_elementals_enemy_difficult_cells(
    units: Iterable[Unit],
    mover: Unit,
) -> set[tuple[int, int]]:
    """Cells treated as Difficult Terrain for `mover` due to enemy Conjure Minor Elementals.

    Ground in the 15-foot Emanation is Difficult Terrain for the caster's enemies
    only — never for the caster or allies (Spell Descriptions -> Conjure Minor
    Elementals, rules/SRD_CC_v5.2.pdf, p. 118).
    """
    if mover.controller == "scenery":
        return set()
    cells: set[tuple[int, int]] = set()
    for unit in units:
        if unit.controller == mover.controller or unit.controller == "scenery":
            continue
        area = active_conjure_minor_elementals_area(unit)
        if area is None:
            continue
        cells.update((tile.x, tile.y) for tile in area.tiles)
    return cells
