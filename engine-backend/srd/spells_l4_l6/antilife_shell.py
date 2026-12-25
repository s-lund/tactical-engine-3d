"""Antilife Shell (Level 5 Abjuration, Druid) — pure SRD 5.2 specification and barrier rules.

Canonical source: Spell Descriptions -> Antilife Shell (p. 109),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any, Iterable

from srd.c5_l4_l6_spells import SpellSpec

ANTILIFE_SHELL_RADIUS_SQUARES = 2  # 10-foot Emanation (2 squares at 5 ft/sq)
ANTILIFE_SHELL_DURATION_ROUNDS = 600  # Concentration, up to 1 hour
ANTILIFE_SHELL_EXEMPT_TYPES: frozenset[str] = frozenset({"construct", "undead"})

SPELL_SPEC = SpellSpec(
    id="antilife_shell",
    name="Antilife Shell",
    level=5,
    school="abjuration",
    srd_page=109,
    casting_time="Action",
    range_feet=0,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=ANTILIFE_SHELL_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=False,
    combat_mode="emanation_buff",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "antilife_shell": {
        "name": "Antilife Shell",
        "level": 5,
        "school": "abjuration",
        "classes": ["druid"],
    },
}


def is_antilife_shell_affected(unit: Any, caster_id: str) -> bool:
    """SRD p. 109: prevents creatures other than Constructs and Undead from passing/reaching through."""
    if getattr(unit, "id", None) == caster_id:
        return False
    if getattr(unit, "dead", False) or getattr(unit, "hp", 0) <= 0:
        return False
    if getattr(unit, "controller", "") == "scenery":
        return False
    ctype = str(getattr(unit, "creature_type", "humanoid") or "humanoid").strip().lower()
    return ctype not in ANTILIFE_SHELL_EXEMPT_TYPES


def active_antilife_shell_area(caster: Any) -> Any | None:
    if getattr(caster, "dead", False) or getattr(caster, "hp", 0) <= 0:
        return None
    if getattr(caster, "concentrating_ability", None) != "antilife_shell":
        return None
    for area in getattr(caster, "area_effects", ()) or ():
        if getattr(area, "ability_id", None) == "antilife_shell":
            return area
    return None


def antilife_shell_blocked_cells_for(unit: Any, units: Iterable[Any]) -> set[tuple[int, int]]:
    """Cells blocked for `unit` by any active Antilife Shell affecting it."""
    blocked: set[tuple[int, int]] = set()
    u_cells = set(unit.occupied_cells()) if hasattr(unit, "occupied_cells") else set()
    for src in units:
        area = active_antilife_shell_area(src)
        if area is None:
            continue
        if not is_antilife_shell_affected(unit, src.id):
            continue
        area_cells = {(t.x, t.y) for t in area.tiles}
        # SRD 5.2 p. 109: affected creatures cannot pass through the barrier in either direction.
        if not (u_cells & area_cells):
            # Outside creature cannot enter the emanation.
            blocked.update(area_cells)
        else:
            # Inside creature cannot exit through the emanation perimeter (while still able to move inside).
            for ax, ay in area_cells:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nb = (ax + dx, ay + dy)
                        if nb not in area_cells:
                            blocked.add(nb)
    return blocked


def antilife_shell_blocks_attack(
    attacker: Any,
    defender: Any,
    units: Iterable[Any],
    *,
    is_spell: bool = False,
    is_ranged: bool = False,
    has_reach: bool = False,
) -> str | None:
    """SRD p. 109: blocks non-Reach melee attacks by affected creatures across the barrier.

    Constructs, Undead, spells, Ranged weapons, and Reach weapons are permitted through the barrier.
    """
    if is_spell or is_ranged or has_reach:
        return None
    a_cells = set(attacker.occupied_cells())
    d_cells = set(defender.occupied_cells())
    for src in units:
        area = active_antilife_shell_area(src)
        if area is None:
            continue
        if not is_antilife_shell_affected(attacker, src.id):
            continue
        area_cells = {(t.x, t.y) for t in area.tiles}
        a_in = bool(a_cells & area_cells)
        d_in = bool(d_cells & area_cells)
        if a_in != d_in:
            return (
                f"Antilife Shell prevents {attacker.name} from reaching through the barrier "
                "(only Constructs, Undead, spells, Ranged weapons, or Reach weapons can pass through)."
            )
    return None


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Antilife Shell in the shared ability catalog."""
    abilities["antilife_shell"] = definition(
        id="antilife_shell",
        label="Antilife Shell",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=ANTILIFE_SHELL_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="antilife_shell",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "Action. Concentration, up to 1 hour (SRD 5.2 p. 109). 10-ft Emanation "
            "prevents creatures other than Constructs and Undead from passing or "
            "reaching through it (spells, Ranged, and Reach weapons still pass). "
            "Ends immediately if you move to force an affected creature through the barrier."
        ),
    )
