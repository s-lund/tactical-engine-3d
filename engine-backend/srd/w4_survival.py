"""W4 Batch B — Survival, Rest, Light & Logistics (7 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Continual Flame p. 119, Create or Destroy
Water p. 121, Floating Disk p. 133, Gentle Repose p. 135, Mending p. 148,
Purify Food and Drink p. 157, Rope Trick p. 159), Darkness (p. 122),
Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept (p. 78),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from los import has_los, occluder_cells
from models import AreaEffect, Unit

W4_BATCH_B_SPELLS: frozenset[str] = frozenset({
    "mending",
    "create_or_destroy_water",
    "purify_food_and_drink",
    "floating_disk",
    "continual_flame",
    "gentle_repose",
    "rope_trick",
})

# SRD 5.2 Ritual tags for Batch B:
# - Purify Food and Drink (p. 157): Action or Ritual
# - Floating Disk (p. 133): Action or Ritual
# - Gentle Repose (p. 135): Action or Ritual
# (Mending, Create or Destroy Water, Continual Flame, and Rope Trick are NOT Rituals.)
W4_BATCH_B_RITUALS: frozenset[str] = frozenset({
    "purify_food_and_drink",
    "floating_disk",
    "gentle_repose",
})

# Durations in 6-second rounds.
ONE_HOUR_ROUNDS = 600
TEN_DAYS_ROUNDS = 144_000  # 10 * 24 * 600

# Consumed material costs (SRD 5.2 p. 119, p. 135) & Floating Disk capacity (p. 133).
CONTINUAL_FLAME_COST_GP = 50
GENTLE_REPOSE_COST_CP = 2
FLOATING_DISK_CAPACITY_LB = 500.0

# Truthful combat disabled reasons (accepted B3 contract).
MENDING_COMBAT_REASON = "1-minute casting time; cast outside combat."
CREATE_DESTROY_WATER_EMPTY_REASON = (
    "No fog or exposed flames within 30 ft to affect."
)
PURIFY_FOOD_COMBAT_REASON = "No tainted food or drink to purify in this fight."
FLOATING_DISK_COMBAT_REASON = "Cast outside combat to haul heavy loads."
CONTINUAL_FLAME_LIT_REASON = "No dark area or magical darkness to illuminate in this fight."
CONTINUAL_FLAME_GOLD_REASON = (
    "Requires ruby dust worth 50 gp (consumed by the spell)."
)
GENTLE_REPOSE_EMPTY_REASON = "No unprotected corpse within Touch range (5 ft)."
ROPE_TRICK_COMBAT_REASON = "Cast outside combat to open a 1-hour extradimensional shelter."


def is_continual_flame_active(unit: Unit) -> bool:
    """True when this unit carries an active Continual Flame (lit or covered)."""
    return (
        "continual_flame" in unit.conditions
        or "continual_flame_covered" in unit.conditions
        or any(e.get("spell") == "continual_flame" for e in unit.status_sources)
    )


def is_continual_flame_covered(unit: Unit) -> bool:
    """True when the unit's Continual Flame is currently covered/hidden."""
    if "continual_flame_covered" in unit.conditions:
        return True
    return any(
        e.get("spell") == "continual_flame" and e.get("covered")
        for e in unit.status_sources
    )


def is_continual_flame_lit(unit: Unit) -> bool:
    """True when this unit carries an uncovered Continual Flame projecting 20/20-ft light."""
    return is_continual_flame_active(unit) and not is_continual_flame_covered(unit)


def is_floating_disk_active(unit: Unit) -> bool:
    """True when this unit currently maintains an active Floating Disk."""
    return (
        unit.timed_conditions.get("floating_disk", 0) > 0
        or "floating_disk" in unit.conditions
        or any(e.get("spell") == "floating_disk" for e in unit.status_sources)
    )


def is_gentle_repose_active(unit: Unit) -> bool:
    """True when this unit's corpse is currently protected by Gentle Repose."""
    return (
        "gentle_repose" in unit.conditions
        or any(e.get("spell") == "gentle_repose" for e in unit.status_sources)
    )


def water_cube_reach_squares(slot_level: int = 1) -> int:
    """Create or Destroy Water p. 121: 30-ft range + 30-ft Cube (+5 ft/slot above 1).

    The near edge of the Cube can be placed up to 30 ft (6 squares) away, so
    targets within 30 ft + cube size can be encompassed by the Cube.
    """
    cube_sq = 6 + max(0, slot_level - 1)
    return 6 + cube_sq


def combat_fog_targets(game, caster: Unit, slot_level: int = 1) -> list[tuple[Unit, AreaEffect]]:
    """Active Fog Cloud areas reachable by Destroy Water (30-ft Cube within 30 ft)."""
    origin = (caster.position.x, caster.position.y)
    max_sq = water_cube_reach_squares(slot_level)
    hits: list[tuple[Unit, AreaEffect]] = []
    for owner in sorted(game.units.values(), key=lambda u: u.id):
        for area in owner.area_effects:
            if area.ability_id != "fog_cloud":
                continue
            if any(
                max(abs(t.x - origin[0]), abs(t.y - origin[1])) <= max_sq
                for t in area.tiles
            ):
                hits.append((owner, area))
    return hits


def combat_exposed_flame_targets(game, caster: Unit, slot_level: int = 1) -> list[tuple[str, Unit]]:
    """Exposed flames reachable by Create Water rain (never quenches Continual Flame).

    Returns a list of (kind, unit) where kind is 'burning_object' or 'lit_torch'.
    """
    origin = (caster.position.x, caster.position.y)
    max_sq = water_cube_reach_squares(slot_level)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    hits: list[tuple[str, Unit]] = []
    for unit in sorted(game.units.values(), key=lambda u: u.id):
        pos = (unit.position.x, unit.position.y)
        dist = max(abs(pos[0] - origin[0]), abs(pos[1] - origin[1]))
        if dist > max_sq:
            continue
        if unit.controller == "scenery" and getattr(unit, "object_burning", False):
            hits.append(("burning_object", unit))
            continue
        if (
            unit.controller != "scenery"
            and not unit.dead
            and unit.carried_light.get("item") == "torch"
            and (pos == origin or has_los(origin, pos, blockers))
        ):
            hits.append(("lit_torch", unit))
    return hits


def combat_gentle_repose_targets(game, caster: Unit) -> list[Unit]:
    """Dead corpses within Touch range (5 ft / 1 square) not already under Gentle Repose."""
    origin = (caster.position.x, caster.position.y)
    targets: list[Unit] = []
    for unit in sorted(game.units.values(), key=lambda u: u.id):
        if unit.controller == "scenery" or not unit.dead:
            continue
        if is_gentle_repose_active(unit):
            continue
        pos = (unit.position.x, unit.position.y)
        if max(abs(pos[0] - origin[0]), abs(pos[1] - origin[1])) <= 1:
            targets.append(unit)
    return targets


def install(catalog: dict, cls) -> None:
    """Register all 7 W4 Batch B survival/rest/light/logistics spells."""
    catalog["mending"] = cls(
        id="mending",
        label="Mending",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="mending",
        delivery="buff",
        description=(
            "1 minute. Touch an object to seamlessly repair a single break or tear "
            "no larger than 1 ft in any dimension (cannot restore magic to a magic item)."
        ),
        requires_los=False,
    )
    catalog["create_or_destroy_water"] = cls(
        id="create_or_destroy_water",
        label="Create or Destroy Water",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="create_or_destroy_water",
        delivery="buff",
        description=(
            "Action. 30 ft. Create up to 10 gal of clean water or rain in a 30-ft Cube "
            "extinguishing exposed flames; or destroy up to 10 gal of water or fog in a "
            "30-ft Cube (+10 gal or +5 ft Cube per slot above 1)."
        ),
        requires_los=False,
    )
    catalog["purify_food_and_drink"] = cls(
        id="purify_food_and_drink",
        label="Purify Food and Drink",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="purify_food_and_drink",
        delivery="buff",
        description=(
            "Action or Ritual. Remove poison and rot from nonmagical food and drink "
            "in a 5-ft-radius Sphere within 10 ft."
        ),
        requires_los=False,
    )
    catalog["floating_disk"] = cls(
        id="floating_disk",
        label="Floating Disk",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="floating_disk",
        delivery="buff",
        description=(
            "Action or Ritual. Conjure a 3-ft-diameter force disk floating 3 ft above "
            "the ground for 1 hour, carrying up to 500 lb and following within 20 ft."
        ),
        requires_los=False,
    )
    catalog["continual_flame"] = cls(
        id="continual_flame",
        label="Continual Flame",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="continual_flame",
        delivery="buff",
        description=(
            "Action. Touch an object (consumes 50 gp ruby dust). A heatless, fuel-free "
            "flame sheds Bright Light 20 ft and Dim Light 20 ft farther until dispelled; "
            "can be covered or hidden, never smothered or quenched."
        ),
        requires_los=False,
    )
    catalog["gentle_repose"] = cls(
        id="gentle_repose",
        label="Gentle Repose",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=TEN_DAYS_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="gentle_repose",
        delivery="buff",
        description=(
            "Action or Ritual. Touch a corpse (consumes 2 cp). For 10 days it is "
            "protected from decay, cannot become Undead, and days under this spell "
            "do not count against raise-dead time limits."
        ),
        requires_los=False,
    )
    catalog["rope_trick"] = cls(
        id="rope_trick",
        label="Rope Trick",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="rope_trick",
        delivery="buff",
        description=(
            "Action. Touch a segment of rope to open an Invisible 1-hour extradimensional "
            "shelter holding up to eight Medium or smaller creatures — enabling a safe "
            "1-hour Short Rest in cleared dungeon rooms."
        ),
        requires_los=False,
    )
