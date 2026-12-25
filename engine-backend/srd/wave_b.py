"""C2 Wave B Level 2 combat spells and Verbal-component helpers.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Wave B covers: warding_bond, pass_without_trace, silence, spike_growth,
enhance_ability, calm_emotions, enlarge_reduce, flaming_sphere, gust_of_wind,
and moonbeam, plus their later-turn follow-up controls and Silence Verbal rules.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

from los import has_los
from models import Unit, Vec2

# Verified directly against rules/SRD_CC_v5.2.pdf pp. 107-175.
# All other live/planned L0-L2 spells include a Verbal (V) component.
NON_VERBAL_SPELLS: frozenset[str] = frozenset({
    "mind_spike",
    "ice_knife",
    "true_strike",
    "minor_illusion",
    "message",
    "illusory_script",
    "counterspell",
    "hypnotic_pattern",
})

WAVE_B_SPELLS: frozenset[str] = frozenset({
    "warding_bond",
    "pass_without_trace",
    "silence",
    "spike_growth",
    "enhance_ability",
    "calm_emotions",
    "enlarge_reduce",
    "flaming_sphere",
    "gust_of_wind",
    "moonbeam",
})

WAVE_B_FOLLOWUPS: frozenset[str] = frozenset({
    "move_flaming_sphere",
    "redirect_gust_of_wind",
    "move_moonbeam",
})

WAVE_B_AREAS: frozenset[str] = frozenset({
    "silence",
    "spike_growth",
    "calm_emotions",
    "flaming_sphere",
    "gust_of_wind",
    "moonbeam",
    "move_flaming_sphere",
    "redirect_gust_of_wind",
    "move_moonbeam",
})

ENHANCE_ABILITIES: tuple[str, ...] = (
    "strength",
    "dexterity",
    "intelligence",
    "wisdom",
    "charisma",
)

SIZE_ORDER: tuple[str, ...] = (
    "tiny",
    "small",
    "medium",
    "large",
    "huge",
    "gargantuan",
)

SILENCE_CAST_REASON = "Silence prevents casting spells with a Verbal component."


def requires_verbal(ability_id: str, ability_kind: str = "spell") -> bool:
    """True when casting this spell requires a Verbal component (SRD 5.2)."""
    if ability_kind not in {"spell", "cantrip"}:
        return False
    if ability_id in {"flame_blade_attack", "hurl_flame"}:
        return False
    return ability_id not in NON_VERBAL_SPELLS


def in_silence_sphere(unit: Unit, units: Iterable[Unit]) -> bool:
    """Silence p162: creature entirely inside a 20-ft-radius Sphere of Silence."""
    if unit.dead or unit.controller == "scenery":
        return False
    cells = set(unit.occupied_cells())
    if not cells:
        return False
    for source in units:
        for area in source.area_effects:
            if area.ability_id == "silence":
                area_cells = {(t.x, t.y) for t in area.tiles}
                if cells.issubset(area_cells):
                    return True
    return False


def in_moonbeam(unit: Unit, units: Iterable[Unit]) -> bool:
    """Moonbeam p150: True if any cell of unit intersects an active Moonbeam."""
    if unit.dead or unit.controller == "scenery":
        return False
    cells = set(unit.occupied_cells())
    for source in units:
        for area in source.area_effects:
            if area.ability_id == "moonbeam":
                if cells.intersection((t.x, t.y) for t in area.tiles):
                    return True
    return False


def pass_without_trace_bonus(unit: Unit, units: Iterable[Unit]) -> int:
    """Pass without Trace p151: +10 Stealth within 30-ft Emanation of friendly caster."""
    if unit.dead or unit.hp <= 0:
        return 0
    for caster in units:
        if (
            caster.concentrating_ability == "pass_without_trace"
            and caster.controller == unit.controller
            and caster.hp > 0
            and not caster.dead
        ):
            dist = max(
                abs(caster.position.x - unit.position.x),
                abs(caster.position.y - unit.position.y),
            )
            if dist <= 6:
                return 10
    return 0


def enhance_ability_adv(unit: Unit, ability_name: str) -> bool:
    """Enhance Ability p127: Advantage on ability checks using the chosen ability."""
    from srd.status import active_sources

    ability_key = ability_name.strip().lower()
    for effect in active_sources(unit):
        if effect.get("spell") == "enhance_ability" and effect.get("ability") == ability_key:
            return True
    return False


def enlarge_reduce_mode(unit: Unit) -> str:
    """Enlarge/Reduce p127: active 'enlarge' or 'reduce' mode on unit, else ''."""
    from srd.status import active_sources

    for effect in active_sources(unit):
        if effect.get("spell") == "enlarge_reduce":
            mode = str(effect.get("mode") or "")
            if mode in {"enlarge", "reduce"}:
                return mode
    if "enlarged" in unit.conditions:
        return "enlarge"
    if "reduced" in unit.conditions:
        return "reduce"
    return ""


def warding_bond_caster(unit: Unit, units: Iterable[Unit]) -> Unit | None:
    """Warding Bond p173: active caster if alive and within 60 ft (12 squares)."""
    from srd.status import active_sources

    roster = {u.id: u for u in units}
    for effect in active_sources(unit):
        if effect.get("spell") != "warding_bond":
            continue
        caster = roster.get(effect.get("source", ""))
        if caster is None or caster.dead or caster.hp <= 0:
            continue
        dist = max(
            abs(caster.position.x - unit.position.x),
            abs(caster.position.y - unit.position.y),
        )
        if dist <= 12:
            return caster
    return None


def is_calm_indifferent(unit: Unit) -> bool:
    """Calm Emotions p114: creature is Indifferent to Hostile foes."""
    from srd.status import active_sources

    return any(
        effect.get("spell") == "calm_emotions" and effect.get("mode") == "indifferent"
        for effect in active_sources(unit)
    )


def is_calm_suppressed(unit: Unit) -> bool:
    """Calm Emotions p114: Charmed and Frightened suppressed + Immunity."""
    from srd.status import active_sources

    return any(
        effect.get("spell") == "calm_emotions" and effect.get("mode") == "suppress"
        for effect in active_sources(unit)
    )


def size_step(size: str, delta: int) -> str:
    """Increase or decrease creature size category by delta steps."""
    key = (size or "medium").lower()
    idx = SIZE_ORDER.index(key) if key in SIZE_ORDER else 2
    return SIZE_ORDER[max(0, min(len(SIZE_ORDER) - 1, idx + delta))]


def find_enlarged_anchor(
    unit: Unit,
    *,
    width: int,
    height: int,
    blocked_cells: set[tuple[int, int]],
) -> tuple[int, int] | None:
    """Find a legal 2x2 anchor containing unit's current 1x1 cell, or None."""
    ox, oy = unit.position.x, unit.position.y
    own = set(unit.occupied_cells())
    for ax, ay in ((ox, oy), (ox - 1, oy), (ox, oy - 1), (ox - 1, oy - 1)):
        if ax < 0 or ay < 0 or ax + 2 > width or ay + 2 > height:
            continue
        cells = {(ax + dx, ay + dy) for dx in range(2) for dy in range(2)}
        if not (cells - own).intersection(blocked_cells):
            return (ax, ay)
    return None


def gust_line_cells(
    origin: tuple[int, int],
    aim: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
    length_cells: int = 12,
) -> list[Vec2]:
    """Gust of Wind p138: 60-ft long, 10-ft wide Line blasting from origin toward aim."""
    ox, oy = origin
    dx, dy = aim[0] - ox, aim[1] - oy
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return []
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    cardinal = (dx == 0) or (dy == 0)
    cells: list[Vec2] = []
    for x in range(width):
        for y in range(height):
            rx, ry = x - ox, y - oy
            along = rx * ux + ry * uy
            across = rx * px + ry * py
            if not (0.0 < along <= length_cells + 0.01):
                continue
            if cardinal:
                # Exact 2-tile width (10 ft) along cardinal axis.
                if not (-0.01 <= across <= 1.01):
                    continue
            else:
                if abs(across) > 0.76:
                    continue
            if (x, y) in blockers:
                continue
            if has_los(origin, (x, y), blockers):
                cells.append(Vec2(x=x, y=y))
    return cells


def install(catalog: dict, cls: type) -> None:
    """Install all 10 Wave B Level 2 spells and 3 later-turn follow-up controls."""
    catalog["warding_bond"] = cls(
        id="warding_bond",
        label="Warding Bond",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally",
        multi_confirm=False,
        icon="warding_bond",
        delivery="buff",
        description=(
            "Action. Touch another willing ally. For 1 hour while within 60 ft, "
            "it gains +1 AC, +1 to saving throws, and Resistance to all damage; "
            "each time it takes damage, you take the same amount."
        ),
        requires_los=False,
    )
    catalog["pass_without_trace"] = cls(
        id="pass_without_trace",
        label="Pass without Trace",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=600,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="pass_without_trace",
        delivery="buff",
        description=(
            "Action. Self, 30-ft Emanation. Concentration, up to 1 hour. "
            "You and allies in the aura gain +10 to Dexterity (Stealth) checks."
        ),
        requires_los=False,
    )
    catalog["silence"] = cls(
        id="silence",
        label="Silence",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="silence",
        delivery="buff",
        description=(
            "Action. 120 ft. 20-ft-radius Sphere, Concentration up to 10 minutes. "
            "Creatures entirely inside are Deafened, immune to Thunder damage, "
            "and cannot cast spells with Verbal components."
        ),
        requires_los=True,
    )
    catalog["spike_growth"] = cls(
        id="spike_growth",
        label="Spike Growth",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=100,
        range_feet=150,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="spike_growth",
        delivery="buff",
        description=(
            "Action. 150 ft. 20-ft-radius Sphere, Concentration up to 10 minutes. "
            "Difficult Terrain; moving into or within the area deals 2d4 Piercing "
            "damage for every 5 feet traveled."
        ),
        requires_los=True,
    )
    catalog["enhance_ability"] = cls(
        id="enhance_ability",
        label="Enhance Ability",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="enhance_ability",
        delivery="buff",
        description=(
            "Action. Touch. Concentration, up to 1 hour. Choose Strength, Dexterity, "
            "Intelligence, Wisdom, or Charisma; target gains Advantage on ability checks "
            "using that ability. +1 target per higher slot."
        ),
        requires_los=False,
    )
    catalog["calm_emotions"] = cls(
        id="calm_emotions",
        label="Calm Emotions",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="calm_emotions",
        delivery="buff",
        save_ability="CHA",
        description=(
            "Action. 60 ft. 20-ft-radius Sphere, Concentration up to 1 minute. "
            "Humanoids make a Charisma save or have Charmed/Frightened suppressed "
            "(with Immunity) or become Indifferent until they or allies take damage."
        ),
        requires_los=True,
    )
    catalog["enlarge_reduce"] = cls(
        id="enlarge_reduce",
        label="Enlarge/Reduce",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="enlarge_reduce",
        delivery="buff",
        save_ability="CON",
        description=(
            "Action. 30 ft. Concentration, up to 1 minute. Enlarge (size +1, STR Adv, "
            "+1d4 weapon damage) or Reduce (size -1, STR Disadv, -1d4 weapon damage, "
            "min 1). Unwilling creatures make a Constitution save."
        ),
        requires_los=True,
    )
    catalog["flaming_sphere"] = cls(
        id="flaming_sphere",
        label="Flaming Sphere",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="flaming_sphere",
        delivery="buff",
        save_ability="DEX",
        description=(
            "Action. 60 ft. Unoccupied ground tile, Concentration up to 1 minute. "
            "Creatures ending their turn within 5 ft make a Dexterity save or take "
            "2d6 Fire damage (half on success). Bonus Action moves 30 ft and rams. "
            "+1d6 per higher slot."
        ),
        requires_los=True,
    )
    catalog["gust_of_wind"] = cls(
        id="gust_of_wind",
        label="Gust of Wind",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="gust_of_wind",
        delivery="buff",
        save_ability="STR",
        description=(
            "Action. Self, 60-ft long, 10-ft wide Line. Concentration, up to 1 minute. "
            "Strength save on cast and turn end or pushed 15 ft away. Moving toward you "
            "costs double movement. Disperses fog. Bonus Action redirects."
        ),
        requires_los=False,
    )
    catalog["moonbeam"] = cls(
        id="moonbeam",
        label="Moonbeam",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="moonbeam",
        delivery="buff",
        save_ability="CON",
        description=(
            "Action. 120 ft. 5-ft-radius Cylinder, Dim Light, Concentration up to 1 minute. "
            "Constitution save on cast, move into, entry, or turn end (once/turn): "
            "2d10 Radiant (half on success) and reverts shape-shifters. Magic action "
            "moves 60 ft. +1d10 per higher slot."
        ),
        requires_los=True,
    )

    # Dynamic later-turn controls while concentrating on Wave B persistent spells.
    catalog["move_flaming_sphere"] = cls(
        id="move_flaming_sphere",
        label="Move Flaming Sphere",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="flaming_sphere",
        delivery="buff",
        save_ability="DEX",
        description=(
            "Bonus Action. Roll your Flaming Sphere up to 30 ft; clicking a creature "
            "rams it for an immediate Dexterity save and parks the sphere adjacent."
        ),
        requires_los=False,
    )
    catalog["redirect_gust_of_wind"] = cls(
        id="redirect_gust_of_wind",
        label="Redirect Gust of Wind",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="gust_of_wind",
        delivery="buff",
        save_ability="STR",
        description=(
            "Bonus Action. Redirect your 60-ft by 10-ft Gust of Wind Line from your "
            "current position."
        ),
        requires_los=False,
    )
    catalog["move_moonbeam"] = cls(
        id="move_moonbeam",
        label="Move Moonbeam",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="moonbeam",
        delivery="buff",
        save_ability="CON",
        description=(
            "Magic action. Move your Moonbeam Cylinder up to 60 ft; creatures whose "
            "spaces it enters make a Constitution save (once per turn)."
        ),
        requires_los=False,
    )
