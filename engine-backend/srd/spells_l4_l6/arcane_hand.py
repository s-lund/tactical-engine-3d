"""Arcane Hand (Level 5 Evocation, Sorcerer, Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions → Arcane Hand (p. 110),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any, Literal

from srd.c5_l4_l6_spells import SpellSpec

ARCANE_HAND_AC = 20
ARCANE_HAND_RANGE_FEET = 120
ARCANE_HAND_MOVE_FEET = 60  # 12 squares
ARCANE_HAND_MOVE_SQUARES = 12
ARCANE_HAND_DURATION_ROUNDS = 10  # Concentration, up to 1 minute
ARCANE_HAND_FOOTPRINT = 2  # Large (2x2 squares = 10x10 ft)

ArcaneHandMode = Literal[
    "clenched_fist",
    "forceful_hand",
    "grasping_hand",
    "grasping_crush",
    "interposing_hand",
]

ARCANE_HAND_MODES: tuple[ArcaneHandMode, ...] = (
    "clenched_fist",
    "forceful_hand",
    "grasping_hand",
    "grasping_crush",
    "interposing_hand",
)

ARCANE_HAND_MODE_LABELS: dict[str, str] = {
    "clenched_fist": "Clenched Fist (Force strike)",
    "forceful_hand": "Forceful Hand (STR save push)",
    "grasping_hand": "Grasping Hand (DEX save grapple)",
    "grasping_crush": "Grasping Hand: Crush (Bludgeoning damage)",
    "interposing_hand": "Interposing Hand (Half Cover + Difficult Terrain)",
}

HUGE_OR_SMALLER_SIZES: frozenset[str] = frozenset({"tiny", "small", "medium", "large", "huge"})


def clenched_fist_dice(slot_level: int) -> int:
    """Clenched Fist (p. 110): 5d8 Force at L5, +2d8 per slot level above 5."""
    rank = max(5, int(slot_level))
    return 5 + 2 * (rank - 5)


def grasping_crush_dice(slot_level: int) -> int:
    """Grasping Hand Crush (p. 110): 4d6 + mod Bludgeoning at L5, +2d6 per slot level above 5."""
    rank = max(5, int(slot_level))
    return 4 + 2 * (rank - 5)


def forceful_hand_push_feet(spellcasting_mod: int) -> int:
    """Forceful Hand (p. 110): push up to 5 ft + 5 × spellcasting ability modifier."""
    return max(5, 5 + 5 * max(0, int(spellcasting_mod)))


def hand_footprint_cells(origin: tuple[int, int]) -> list[tuple[int, int]]:
    """Return the 2×2 Large footprint cells for the hand at `origin`."""
    ox, oy = origin
    return [(ox + dx, oy + dy) for dx in range(ARCANE_HAND_FOOTPRINT) for dy in range(ARCANE_HAND_FOOTPRINT)]


def hand_distance_to_unit(origin: tuple[int, int], unit: Any) -> int:
    """Chebyshev distance in 5-ft squares between hand footprint and unit footprint."""
    hcells = hand_footprint_cells(origin)
    ucells = list(unit.occupied_cells()) if hasattr(unit, "occupied_cells") else [(unit.position.x, unit.position.y)]
    return min(max(abs(hx - ux), abs(hy - uy)) for hx, hy in hcells for ux, uy in ucells)


def interposing_half_cover_active(
    hand_meta: dict[str, Any] | None,
    caster: Any,
    attacker: Any,
) -> bool:
    """Interposing Hand (p. 110): grants caster Half Cover (+2 AC/+2 DEX saves) when hand is between/at origin."""
    if not isinstance(hand_meta, dict) or hand_meta.get("mode") != "interposing_hand":
        return False
    origin = hand_meta.get("origin")
    if not origin or len(origin) != 2:
        return False
    hcells = set(hand_footprint_cells((int(origin[0]), int(origin[1]))))
    # Originates from the hand's space or lies on the bounding box between attacker and caster.
    ax, ay = attacker.position.x, attacker.position.y
    cx, cy = caster.position.x, caster.position.y
    if (ax, ay) in hcells:
        return True
    min_x, max_x = min(ax, cx), max(ax, cx)
    min_y, max_y = min(ay, cy), max(ay, cy)
    return any(min_x <= hx <= max_x and min_y <= hy <= max_y for hx, hy in hcells)


SPELL_SPEC = SpellSpec(
    id="arcane_hand",
    name="Arcane Hand",
    level=5,
    school="evocation",
    srd_page=110,
    casting_time="Action",
    range_feet=ARCANE_HAND_RANGE_FEET,
    components="V, S, M (an eggshell and a glove)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=ARCANE_HAND_DURATION_ROUNDS,
    save_ability="STR",
    damage_dice="5d8",
    damage_type="force",
    upcast_scaling="+2d8 Clenched Fist and +2d6 Grasping Hand per slot level above 5",
    exploration_consumer=False,
    combat_mode="summoned_object_control",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "arcane_hand": {
        "name": "Arcane Hand",
        "level": 5,
        "school": "evocation",
        "classes": ["sorcerer", "wizard"],
    },
}

FOLLOWUP_IDS: frozenset[str] = frozenset({"arcane_hand_command"})
AREA_IDS: frozenset[str] = frozenset({"arcane_hand"})
CHOICE_IDS: frozenset[str] = frozenset({"arcane_hand", "arcane_hand_command"})
ICON_IDS: tuple[str, ...] = ("arcane_hand",)


def granted_followups(unit: Any) -> tuple[str, ...]:
    """Expose Bonus Action `arcane_hand_command` while caster concentrates on an active Arcane Hand."""
    if getattr(unit, "concentrating_ability", "") == "arcane_hand" and isinstance(
        getattr(unit, "spell_modifiers", {}).get("arcane_hand"), dict
    ):
        return ("arcane_hand_command",)
    return ()


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Arcane Hand (Action) and Arcane Hand: Command (Bonus Action follow-up)."""
    abilities["arcane_hand"] = definition(
        id="arcane_hand",
        label="Arcane Hand",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=ARCANE_HAND_DURATION_ROUNDS,
        range_feet=ARCANE_HAND_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="arcane_hand",
        delivery="area",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action. Concentration, 1 min. Summon a Large Force hand (AC 20, HP = your HP max) "
            "within 120 ft. On cast and as a Bonus Action later, move it up to 60 ft and choose "
            "Clenched Fist (5d8 Force, +2d8/slot), Forceful Hand (STR save push), Grasping Hand "
            "(DEX save grapple; Bonus Action 4d6+mod crush, +2d6/slot), or Interposing Hand "
            "(Half Cover + enemy Difficult Terrain)."
        ),
    )
    abilities["arcane_hand_command"] = definition(
        id="arcane_hand_command",
        label="Arcane Hand: Command",
        kind="feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=ARCANE_HAND_RANGE_FEET,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="arcane_hand",
        delivery="buff",
        description=(
            "Bonus Action (no spell slot). Move your Arcane Hand up to 60 ft and execute "
            "Clenched Fist, Forceful Hand, Grasping Hand (or Crush), or Interposing Hand."
        ),
    )
