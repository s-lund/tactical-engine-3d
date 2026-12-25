"""C2 Wave D1 spells: utility, vision, control, metal, mobility, and exploration healing.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Wave D1 covers: darkness, darkvision, heat_metal, suggestion, jump,
prayer_of_healing, and levitate, plus their dynamic follow-ups
(heat_metal_burn, jump_leap, levitate_altitude).
"""

from __future__ import annotations

from collections.abc import Iterable

from los import has_los
from models import Unit, Vec2

WAVE_D_SPELLS: frozenset[str] = frozenset({
    "darkness",
    "darkvision",
    "heat_metal",
    "suggestion",
    "jump",
    "prayer_of_healing",
    "levitate",
    "spider_climb",
})

WAVE_D_FOLLOWUPS: frozenset[str] = frozenset({
    "heat_metal_burn",
    "jump_leap",
    "levitate_altitude",
})

WAVE_D_AREAS: frozenset[str] = frozenset({
    "darkness",
})

# Bounded tactical choices for Suggestion (user adaptation A3, C2 Wave D1).
SUGGESTION_MODES: tuple[tuple[str, str], ...] = (
    ("retreat", "Retreat — move away from the fight by the safest route"),
    ("stand_down", "Stand Down — cease hostilities and take no offensive actions"),
    ("drop_withdraw", "Drop & Withdraw — drop held weapon and back away (ends when done)"),
)

# Equipment → Weapons, rules/SRD_CC_v5.2.pdf: manufactured metal weapons.
METAL_WEAPON_IDS: frozenset[str] = frozenset({
    "battleaxe",
    "dagger",
    "flail",
    "glaive",
    "greataxe",
    "greatsword",
    "halberd",
    "handaxe",
    "hatchet",
    "javelin",
    "lance",
    "light_hammer",
    "longsword",
    "mace",
    "maul",
    "morningstar",
    "pike",
    "rapier",
    "scimitar",
    "shortsword",
    "sickle",
    "spear",
    "trident",
    "war_pick",
    "warhammer",
})

METAL_WEAPON_TOKENS: frozenset[str] = frozenset({
    "axe",
    "battleaxe",
    "blade",
    "dagger",
    "flail",
    "glaive",
    "greataxe",
    "greatsword",
    "halberd",
    "handaxe",
    "hatchet",
    "javelin",
    "lance",
    "longsword",
    "mace",
    "maul",
    "morningstar",
    "pick",
    "pike",
    "rapier",
    "scimitar",
    "shortsword",
    "sickle",
    "spear",
    "sword",
    "trident",
    "warhammer",
})

NON_METAL_WEAPON_TOKENS: frozenset[str] = frozenset({
    "bite",
    "bolt",
    "bow",
    "claw",
    "club",
    "crossbow",
    "fist",
    "flame",
    "greatclub",
    "horn",
    "quarterstaff",
    "ray",
    "slam",
    "sling",
    "staff",
    "tail",
    "torch",
    "unarmed",
    "wisp",
})

# Sandbox default armored templates (when armor_category is "unknown").
METAL_ARMOR_SANDBOX_KINDS: frozenset[str] = frozenset({
    "fighter",
    "paladin",
    "cleric",
})

PRAYER_OF_HEALING_COMBAT_REASON = (
    "Prayer of Healing requires 10 minutes out of combat (use while resting in exploration)."
)


def _has_metal_armor(unit: Unit) -> bool:
    """True when unit wears manufactured Medium or Heavy metal armor."""
    if unit.wild_shape_backup or unit.controller == "scenery":
        return False
    if unit.creature_type in {"beast", "ooze", "plant"} and unit.armor_category not in {"medium", "heavy"}:
        return False
    if unit.armor_category in {"medium", "heavy"}:
        return True
    if unit.armor_category == "unknown" and "mage_armor" not in unit.conditions:
        if unit.kind in METAL_ARMOR_SANDBOX_KINDS or unit.class_kit in METAL_ARMOR_SANDBOX_KINDS:
            return True
    return False


def _has_metal_weapon(unit: Unit) -> bool:
    """True when unit currently holds a manufactured metal weapon."""
    if unit.dropped_weapon or unit.wild_shape_backup or unit.controller == "scenery":
        return False
    if unit.attack_kind == "ranged_spell":
        return False
    wid = (unit.equipped_weapon_id or "").strip().lower()
    if wid:
        stem = wid.split(":", 1)[0]
        if stem in METAL_WEAPON_IDS:
            return True
        if stem in {"club", "quarterstaff", "greatclub", "shortbow", "longbow", "light_crossbow", "sling", "torch"}:
            return False
    name = (unit.attack_name or "").strip().lower()
    if not name or name == "unarmed strike":
        return False
    compact = name.replace(" ", "_").replace("-", "_")
    if compact in METAL_WEAPON_IDS:
        return True
    tokens = set(name.replace("-", " ").split())
    if tokens & NON_METAL_WEAPON_TOKENS:
        return False
    return bool(tokens & METAL_WEAPON_TOKENS)


def metal_options_for(unit: Unit) -> list[tuple[str, str]]:
    """Return selectable metal object options `(kind, label)` on `unit`.

    User adaptation A2 (C2 Wave D1): if both metal armor and metal weapon exist,
    Heat Metal prompts the caster to choose between them.
    """
    options: list[tuple[str, str]] = []
    if _has_metal_armor(unit):
        options.append(("armor", "Metal Armor (cannot be dropped)"))
    if _has_metal_weapon(unit):
        wname = unit.attack_name or "Metal Weapon"
        options.append(("weapon", f"{wname} (Metal Weapon)"))
    return options


def darkness_sphere_cells(
    origin: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
) -> list[Vec2]:
    """Darkness p122: 15-ft-radius Sphere (Chebyshev radius 3), blocked by opaque walls."""
    ox, oy = origin
    cells: list[Vec2] = []
    for x in range(max(0, ox - 3), min(width, ox + 4)):
        for y in range(max(0, oy - 3), min(height, oy + 4)):
            if max(abs(x - ox), abs(y - oy)) <= 3:
                if (x, y) not in blockers and (
                    (x, y) == (ox, oy) or has_los((ox, oy), (x, y), blockers)
                ):
                    cells.append(Vec2(x=x, y=y))
    return cells


def has_heat_metal_disadv(unit: Unit) -> bool:
    """Heat Metal p140: Disadvantage on attack rolls and ability checks until caster's next turn."""
    return "heat_metal_disadv" in unit.conditions


def heat_metal_source_for_caster(caster: Unit, units: Iterable[Unit]) -> tuple[Unit, dict] | None:
    """Return `(target, effect)` for caster's active Heat Metal Concentration."""
    if caster.concentrating_ability != "heat_metal":
        return None
    from srd.status import active_sources

    for target in units:
        if target.dead or target.hp <= 0:
            continue
        for effect in active_sources(target):
            if effect.get("spell") == "heat_metal" and effect.get("source") == caster.id:
                return target, effect
    return None


def suggestion_effect(unit: Unit) -> dict | None:
    """Return active Suggestion status source on `unit`, if any."""
    from srd.status import active_sources

    for effect in active_sources(unit):
        if effect.get("spell") == "suggestion":
            return effect
    return None


def is_levitated(unit: Unit) -> bool:
    """True when unit is currently suspended aloft by Levitate."""
    return "levitate" in unit.conditions and unit.flight_altitude_feet > 0


def has_climb_speed(unit: Unit) -> bool:
    """True when unit has a Climb Speed equal to its Speed (Thief, Spider Climb, or printed)."""
    from game_botanical_creatures import botanical_climb_speed_feet
    from srd.c1_support import thief

    return thief(unit) or "spider_climb" in unit.conditions or botanical_climb_speed_feet(unit) > 0


def levitate_target_for_caster(caster: Unit, units: Iterable[Unit]) -> Unit | None:
    """Return the living creature currently targeted by caster's Levitate Concentration."""
    if caster.concentrating_ability != "levitate":
        return None
    for target_id in caster.concentration_target_ids:
        for u in units:
            if u.id == target_id and not u.dead and u.hp > 0:
                return u
    return None


def levitate_adjacent_to_anchor(unit: Unit, units: Iterable[Unit]) -> bool:
    """Levitate p146: push/pull against a fixed object or surface within reach."""
    own = set(unit.occupied_cells())
    for other in units:
        if other.controller != "scenery" or other.dead:
            continue
        for ox, oy in other.occupied_cells():
            for ux, uy in own:
                if max(abs(ox - ux), abs(oy - uy)) == 1:
                    return True
    return False


def levitate_anchor_cells(
    unit: Unit,
    *,
    width: int,
    height: int,
    units: Iterable[Unit],
) -> set[tuple[int, int]]:
    """Cells adjacent to fixed scenery where a levitated creature may push/pull."""
    scenery_cells: set[tuple[int, int]] = set()
    for other in units:
        if other.controller == "scenery" and not other.dead:
            scenery_cells.update(other.occupied_cells())
    anchors: set[tuple[int, int]] = set()
    for sx, sy in scenery_cells:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = sx + dx, sy + dy
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in scenery_cells:
                    anchors.add((nx, ny))
    return anchors


def jump_leap_tiles(
    unit: Unit,
    *,
    width: int,
    height: int,
    occupied: set[tuple[int, int]],
    void_tiles: set[tuple[int, int]],
    grid,
) -> list[Vec2]:
    """Jump p144: empty walkable landing tiles within 30 ft (6 squares) Chebyshev."""
    ox, oy = unit.position.x, unit.position.y
    tiles: list[Vec2] = []
    for x in range(max(0, ox - 6), min(width, ox + 7)):
        for y in range(max(0, oy - 6), min(height, oy + 7)):
            if (x, y) == (ox, oy):
                continue
            if max(abs(x - ox), abs(y - oy)) > 6:
                continue
            footprint = [
                (x + dx, y + dy)
                for dy in range(unit.footprint_h)
                for dx in range(unit.footprint_w)
            ]
            if all(
                0 <= fx < width
                and 0 <= fy < height
                and (fx, fy) not in void_tiles
                and grid.is_walkable(fx, fy, occupied)
                for fx, fy in footprint
            ):
                tiles.append(Vec2(x=x, y=y))
    return tiles


def install(catalog: dict, cls) -> None:
    """Register the 7 Wave D1 spells and 3 dynamic follow-ups.

    Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; see NOTICE.
    """
    catalog["darkness"] = cls(
        id="darkness",
        label="Darkness",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=100,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="darkness",
        delivery="buff",
        description=(
            "Action. 60 ft. 15-ft-radius Sphere of magical Darkness (Heavily Obscured; "
            "Darkvision and nonmagical light cannot see through or illuminate it). "
            "Dispels overlapping light spells of level 2 or lower. Concentration, 10 minutes."
        ),
        requires_los=True,
    )
    catalog["darkvision"] = cls(
        id="darkvision",
        label="Darkvision",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=4800,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="darkvision",
        delivery="buff",
        description=(
            "Action. Touch one willing creature: it gains Darkvision out to 150 feet "
            "for 8 hours (no Concentration)."
        ),
        requires_los=False,
    )
    catalog["heat_metal"] = cls(
        id="heat_metal",
        label="Heat Metal",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="heat_metal",
        delivery="buff",
        description=(
            "Action. 60 ft. Heat a visible metal weapon or Medium/Heavy metal armor red-hot: "
            "2d8 Fire damage (+1d8 per slot above 2). On damage, target makes a Constitution save "
            "or drops a held weapon; if it does not drop it (or wears metal armor), it has "
            "Disadvantage on attacks and ability checks until your next turn. Bonus Action on later "
            "turns to burn again. Concentration, 1 minute."
        ),
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
    )
    catalog["heat_metal_burn"] = cls(
        id="heat_metal_burn",
        label="Heat Metal (Burn)",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="heat_metal",
        delivery="buff",
        description=(
            "Bonus Action (Heat Metal). Cause the heated metal object within 60 ft to deal "
            "its Fire damage again, forcing the Constitution save or Disadvantage."
        ),
        requires_los=False,
    )
    catalog["suggestion"] = cls(
        id="suggestion",
        label="Suggestion",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=4800,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="suggestion",
        delivery="buff",
        description=(
            "Action. 30 ft. Visible creature that can hear you makes a Wisdom save or is Charmed "
            "and obeys your suggestion (Retreat, Stand Down, or Drop & Withdraw). Ends if you or "
            "allies damage it or when Drop & Withdraw completes. Concentration, 8 hours."
        ),
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
    )
    catalog["jump"] = cls(
        id="jump",
        label="Jump",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="jump",
        delivery="buff",
        description=(
            "Bonus Action. Touch one willing creature: for 1 minute (no Concentration), once "
            "per turn it can leap up to 30 feet by spending 10 feet of movement. "
            "+1 creature per slot level above 1."
        ),
        requires_los=False,
    )
    catalog["jump_leap"] = cls(
        id="jump_leap",
        label="Jump Leap",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="empty_tile",
        multi_confirm=False,
        icon="jump",
        delivery="buff",
        description=(
            "Free (Jump spell, once per turn). Spend 10 feet of movement to leap up to 30 feet "
            "to an empty tile, clearing intervening Difficult Terrain and floor hazards."
        ),
        requires_los=False,
    )
    catalog["prayer_of_healing"] = cls(
        id="prayer_of_healing",
        label="Prayer of Healing",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=5,
        target_filter="none",
        multi_confirm=False,
        icon="prayer_of_healing",
        delivery="heal",
        description=(
            "10 minutes (exploration rest action). Up to five creatures within 30 ft gain the "
            "benefits of a Short Rest and regain 2d8 Hit Points (+1d8 per slot above 2). "
            "Each creature can benefit once per Long Rest."
        ),
        requires_los=False,
    )
    catalog["levitate"] = cls(
        id="levitate",
        label="Levitate",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=100,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="levitate",
        delivery="buff",
        description=(
            "Action. 60 ft. One visible creature rises 20 feet vertically (unwilling targets "
            "make a Constitution save). Out of 5-ft melee reach; cannot walk horizontally unless "
            "pushing off fixed scenery. Adjust altitude on later turns; floats gently down when "
            "Concentration ends (0 fall damage). Concentration, 10 minutes."
        ),
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
    )
    catalog["levitate_altitude"] = cls(
        id="levitate_altitude",
        label="Levitate (Altitude)",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="levitate",
        delivery="buff",
        description=(
            "Levitate: toggle the target's altitude between 0 ft and 20 ft (Free if targeting "
            "yourself, Magic action for another creature within 60 ft)."
        ),
        requires_los=False,
    )
    catalog["spider_climb"] = cls(
        id="spider_climb",
        label="Spider Climb",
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
        icon="spider_climb",
        delivery="buff",
        description=(
            "Action. Touch one willing creature: gains a Climb Speed equal to its Speed across "
            "authored elevations and climb links while leaving hands free. +1 creature per slot "
            "level above 2. Concentration, up to 1 hour."
        ),
        requires_los=False,
    )
