"""All 22 remaining Level 3 SRD 5.2 spells — pure rules, class lists, geometry & catalog.

Canonical source: Spell Descriptions & Monsters, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Closes 42/42 (100%) of SRD 5.2 Level 3 spells alongside the 20 already shipped:
  Combat / Tactical (7):
  - Conjure Animals (pp. 117–118)
  - Wind Wall (p. 174)
  - Blink (pp. 113–114)
  - Plant Growth (p. 153)
  - Animate Dead (p. 108; Skeleton p. 322, Zombie p. 340)
  - Magic Circle (pp. 145–146)
  - Gaseous Form (pp. 134–135)

  Exploration / Utility / Ritual (15):
  - Remove Curse (p. 158)
  - Water Breathing (p. 173)
  - Water Walk (pp. 173–174)
  - Tiny Hut (p. 169)
  - Speak with Dead (p. 164)
  - Speak with Plants (p. 164)
  - Sending (p. 161)
  - Tongues (pp. 169–170)
  - Clairvoyance (p. 115)
  - Major Image (p. 147)
  - Meld into Stone (p. 148)
  - Nondetection (p. 151)
  - Phantom Steed (p. 152)
  - Create Food and Water (p. 120)
  - Glyph of Warding (pp. 136–137)
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Literal

from combat import chebyshev_distance
from models import CharacterRecord, Unit, Vec3
from srd.c5_l3_spells import cube_cells, emanation_cells, sphere_cells
from srd.monsters import SKELETON, ZOMBIE

# ---------------------------------------------------------------------------
# Duration constants (6 seconds = 1 round, Playing the Game → Time, SRD 5.2)
# ---------------------------------------------------------------------------
ONE_MINUTE_ROUNDS = 10
TEN_MINUTES_ROUNDS = 100
ONE_HOUR_ROUNDS = 600
EIGHT_HOURS_ROUNDS = 4800
TWENTY_FOUR_HOURS_ROUNDS = 14400
TEN_DAYS_ROUNDS = 144000
RITUAL_EXTRA_ROUNDS = 100  # Spellcasting → Rituals, p. 104 (+10 minutes)

# ---------------------------------------------------------------------------
# Material GP costs (SRD 5.2 Spell Descriptions)
# ---------------------------------------------------------------------------
MAGIC_CIRCLE_COST_GP = 100       # p. 145: salt and powdered silver worth 100+ GP (consumed)
NONDETECTION_COST_GP = 25        # p. 151: pinch of diamond dust worth 25+ GP (consumed)
CLAIRVOYANCE_FOCUS_GP = 100      # p. 115: focus worth 100+ GP (NOT consumed)
GLYPH_OF_WARDING_COST_GP = 200   # p. 136: powdered diamond worth 200+ GP (consumed)

# ---------------------------------------------------------------------------
# Exact SRD 5.2 Class Spell Lists for all 22 remaining Level 3 spells
# Verified directly from Spell Descriptions in rules/SRD_CC_v5.2.pdf.
# ---------------------------------------------------------------------------
L3_REMAINING_SPELL_LISTS: dict[str, list[str]] = {
    # 7 Combat / Tactical
    "conjure_animals": ["druid", "ranger"],
    "wind_wall": ["druid", "ranger"],
    "blink": ["sorcerer", "wizard"],
    "plant_growth": ["bard", "druid", "ranger"],
    "animate_dead": ["cleric", "wizard"],
    "magic_circle": ["cleric", "paladin", "warlock", "wizard"],
    "gaseous_form": ["sorcerer", "warlock", "wizard"],
    # 15 Exploration / Utility / Ritual
    "remove_curse": ["cleric", "paladin", "warlock", "wizard"],
    "water_breathing": ["druid", "ranger", "sorcerer", "wizard"],
    "water_walk": ["cleric", "druid", "ranger", "sorcerer"],
    "tiny_hut": ["bard", "wizard"],
    "speak_with_dead": ["bard", "cleric", "wizard"],
    "speak_with_plants": ["bard", "druid", "ranger"],
    "sending": ["bard", "cleric", "wizard"],
    "tongues": ["bard", "cleric", "sorcerer", "warlock", "wizard"],
    "clairvoyance": ["bard", "cleric", "sorcerer", "wizard"],
    "major_image": ["bard", "sorcerer", "warlock", "wizard"],
    "meld_into_stone": ["cleric", "druid", "ranger"],
    "nondetection": ["bard", "ranger", "wizard"],
    "phantom_steed": ["wizard"],
    "create_food_and_water": ["cleric", "paladin"],
    "glyph_of_warding": ["bard", "cleric", "wizard"],
}

# Structured SRD 5.2 specification table for all 22 spells (merge-ready for spell_lists.json / catalog).
L3_REMAINING_SPELL_SPECS: dict[str, dict[str, Any]] = {
    "conjure_animals": {
        "name": "Conjure Animals",
        "level": 3,
        "school": "conjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["conjure_animals"]),
        "srd_page": "117-118",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 60,
        "concentration": True,
        "duration_rounds": TEN_MINUTES_ROUNDS,
        "upcast": "+1d10 Slashing damage per slot level above 3",
    },
    "wind_wall": {
        "name": "Wind Wall",
        "level": 3,
        "school": "evocation",
        "classes": list(L3_REMAINING_SPELL_LISTS["wind_wall"]),
        "srd_page": "174",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 120,
        "concentration": True,
        "duration_rounds": ONE_MINUTE_ROUNDS,
        "upcast": None,
    },
    "blink": {
        "name": "Blink",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["blink"]),
        "srd_page": "113-114",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 0,
        "concentration": False,
        "duration_rounds": ONE_MINUTE_ROUNDS,
        "upcast": None,
    },
    "plant_growth": {
        "name": "Plant Growth",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["plant_growth"]),
        "srd_page": "153",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 150,
        "concentration": False,
        "duration_rounds": 0,
        "upcast": None,
    },
    "animate_dead": {
        "name": "Animate Dead",
        "level": 3,
        "school": "necromancy",
        "classes": list(L3_REMAINING_SPELL_LISTS["animate_dead"]),
        "srd_page": "108",
        "casting_time": "1 minute",
        "ritual": False,
        "range_feet": 10,
        "concentration": False,
        "duration_rounds": TWENTY_FOUR_HOURS_ROUNDS,
        "upcast": "+2 additional Undead animated or reasserted per slot level above 3",
    },
    "magic_circle": {
        "name": "Magic Circle",
        "level": 3,
        "school": "abjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["magic_circle"]),
        "srd_page": "145-146",
        "casting_time": "1 minute",
        "ritual": False,
        "range_feet": 10,
        "concentration": False,
        "duration_rounds": ONE_HOUR_ROUNDS,
        "material_cost_gp": MAGIC_CIRCLE_COST_GP,
        "material_consumed": True,
        "upcast": "+1 hour duration per slot level above 3",
    },
    "gaseous_form": {
        "name": "Gaseous Form",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["gaseous_form"]),
        "srd_page": "134-135",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 5,
        "concentration": True,
        "duration_rounds": ONE_HOUR_ROUNDS,
        "upcast": "+1 additional willing creature per slot level above 3",
    },
    "remove_curse": {
        "name": "Remove Curse",
        "level": 3,
        "school": "abjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["remove_curse"]),
        "srd_page": "158",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 5,
        "concentration": False,
        "duration_rounds": 0,
        "upcast": None,
    },
    "water_breathing": {
        "name": "Water Breathing",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["water_breathing"]),
        "srd_page": "173",
        "casting_time": "action",
        "ritual": True,
        "range_feet": 30,
        "concentration": False,
        "duration_rounds": TWENTY_FOUR_HOURS_ROUNDS,
        "upcast": None,
    },
    "water_walk": {
        "name": "Water Walk",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["water_walk"]),
        "srd_page": "173-174",
        "casting_time": "action",
        "ritual": True,
        "range_feet": 30,
        "concentration": False,
        "duration_rounds": ONE_HOUR_ROUNDS,
        "upcast": None,
    },
    "tiny_hut": {
        "name": "Tiny Hut",
        "level": 3,
        "school": "evocation",
        "classes": list(L3_REMAINING_SPELL_LISTS["tiny_hut"]),
        "srd_page": "169",
        "casting_time": "1 minute",
        "ritual": True,
        "range_feet": 0,
        "concentration": False,
        "duration_rounds": EIGHT_HOURS_ROUNDS,
        "upcast": None,
    },
    "speak_with_dead": {
        "name": "Speak with Dead",
        "level": 3,
        "school": "necromancy",
        "classes": list(L3_REMAINING_SPELL_LISTS["speak_with_dead"]),
        "srd_page": "164",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 10,
        "concentration": False,
        "duration_rounds": TEN_MINUTES_ROUNDS,
        "upcast": None,
    },
    "speak_with_plants": {
        "name": "Speak with Plants",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["speak_with_plants"]),
        "srd_page": "164",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 0,
        "concentration": False,
        "duration_rounds": TEN_MINUTES_ROUNDS,
        "upcast": None,
    },
    "sending": {
        "name": "Sending",
        "level": 3,
        "school": "divination",
        "classes": list(L3_REMAINING_SPELL_LISTS["sending"]),
        "srd_page": "161",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 0,
        "concentration": False,
        "duration_rounds": 0,
        "upcast": None,
    },
    "tongues": {
        "name": "Tongues",
        "level": 3,
        "school": "divination",
        "classes": list(L3_REMAINING_SPELL_LISTS["tongues"]),
        "srd_page": "169-170",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 5,
        "concentration": False,
        "duration_rounds": ONE_HOUR_ROUNDS,
        "upcast": None,
    },
    "clairvoyance": {
        "name": "Clairvoyance",
        "level": 3,
        "school": "divination",
        "classes": list(L3_REMAINING_SPELL_LISTS["clairvoyance"]),
        "srd_page": "115",
        "casting_time": "10 minutes",
        "ritual": False,
        "range_feet": 5280,
        "concentration": True,
        "duration_rounds": TEN_MINUTES_ROUNDS,
        "material_focus_gp": CLAIRVOYANCE_FOCUS_GP,
        "material_consumed": False,
        "upcast": None,
    },
    "major_image": {
        "name": "Major Image",
        "level": 3,
        "school": "illusion",
        "classes": list(L3_REMAINING_SPELL_LISTS["major_image"]),
        "srd_page": "147",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 120,
        "concentration": True,
        "duration_rounds": TEN_MINUTES_ROUNDS,
        "upcast": "At slot level 4+, lasts until dispelled without requiring Concentration",
    },
    "meld_into_stone": {
        "name": "Meld into Stone",
        "level": 3,
        "school": "transmutation",
        "classes": list(L3_REMAINING_SPELL_LISTS["meld_into_stone"]),
        "srd_page": "148",
        "casting_time": "action",
        "ritual": True,
        "range_feet": 5,
        "concentration": False,
        "duration_rounds": EIGHT_HOURS_ROUNDS,
        "upcast": None,
    },
    "nondetection": {
        "name": "Nondetection",
        "level": 3,
        "school": "abjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["nondetection"]),
        "srd_page": "151",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 5,
        "concentration": False,
        "duration_rounds": EIGHT_HOURS_ROUNDS,
        "material_cost_gp": NONDETECTION_COST_GP,
        "material_consumed": True,
        "upcast": None,
    },
    "phantom_steed": {
        "name": "Phantom Steed",
        "level": 3,
        "school": "illusion",
        "classes": list(L3_REMAINING_SPELL_LISTS["phantom_steed"]),
        "srd_page": "152",
        "casting_time": "1 minute",
        "ritual": True,
        "range_feet": 30,
        "concentration": False,
        "duration_rounds": ONE_HOUR_ROUNDS,
        "upcast": None,
    },
    "create_food_and_water": {
        "name": "Create Food and Water",
        "level": 3,
        "school": "conjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["create_food_and_water"]),
        "srd_page": "120",
        "casting_time": "action",
        "ritual": False,
        "range_feet": 30,
        "concentration": False,
        "duration_rounds": 0,
        "upcast": None,
    },
    "glyph_of_warding": {
        "name": "Glyph of Warding",
        "level": 3,
        "school": "abjuration",
        "classes": list(L3_REMAINING_SPELL_LISTS["glyph_of_warding"]),
        "srd_page": "136-137",
        "casting_time": "1 hour",
        "ritual": False,
        "range_feet": 5,
        "concentration": False,
        "duration_rounds": 0,
        "material_cost_gp": GLYPH_OF_WARDING_COST_GP,
        "material_consumed": True,
        "upcast": "+1d8 Explosive Rune damage per slot level above 3, or store a spell up to slot level",
    },
}

L3_REMAINING_SPELLS: frozenset[str] = frozenset(L3_REMAINING_SPELL_LISTS)

L3_REMAINING_RITUAL_SPELLS: frozenset[str] = frozenset({
    "water_breathing",
    "water_walk",
    "tiny_hut",
    "meld_into_stone",
    "phantom_steed",
})

L3_REMAINING_FOLLOWUPS: frozenset[str] = frozenset({
    "move_conjure_animals",
    "command_undead",
    "move_major_image",
    "end_gaseous_form",
    "exit_meld_into_stone",
})

L3_REMAINING_AREAS: frozenset[str] = frozenset({
    "conjure_animals",
    "move_conjure_animals",
    "wind_wall",
    "plant_growth",
    "animate_dead",
    "magic_circle",
    "major_image",
    "move_major_image",
})

# HUD icon keys required for the 22 remaining L3 spells (1 dedicated key per spell).
L3_REMAINING_ICON_IDS: tuple[str, ...] = tuple(sorted(L3_REMAINING_SPELL_LISTS))

# Truthful combat-context disabled reasons for long-cast or narrative-only exploration spells.
# Every entry here has a full exploration consumer in adventure/w5_l3_world.py.
L3_EXPLORATION_ONLY_COMBAT_REASONS: dict[str, str] = {
    "tiny_hut": "Cast outside combat (1-minute or Ritual casting time).",
    "clairvoyance": "Cast outside combat (10-minute casting time).",
    "phantom_steed": "Cast outside combat (1-minute or Ritual casting time).",
    "glyph_of_warding": "Inscribe outside combat (1-hour casting time); armed glyphs trigger automatically.",
    "speak_with_dead": "Cast outside combat on an intact non-Undead corpse.",
    "sending": "Cast outside combat to send a 25-word telepathic message to a distant creature.",
    "create_food_and_water": "Cast outside combat to conjure 45 lb of food and 30 gallons of water.",
}

# Choice tables grounded in SRD 5.2 text.
CONJURE_ANIMALS_FORMS: tuple[tuple[str, str], ...] = (
    ("wolves", "Spectral Wolves"),
    ("serpents", "Spectral Serpents"),
    ("birds", "Spectral Birds"),
)

WIND_WALL_ORIENTATIONS: tuple[tuple[str, str], ...] = (
    ("east_west", "East–West Wall (50 ft × 5 ft)"),
    ("north_south", "North–South Wall (50 ft × 5 ft)"),
    ("diag_ne_sw", "Diagonal NE–SW Wall (50 ft × 5 ft)"),
    ("diag_nw_se", "Diagonal NW–SE Wall (50 ft × 5 ft)"),
)

MAGIC_CIRCLE_TYPES: tuple[str, ...] = (
    "celestial",
    "elemental",
    "fey",
    "fiend",
    "undead",
)

ANIMATED_UNDEAD_KINDS: tuple[tuple[str, str], ...] = (
    ("skeleton", "Skeleton (AC 14, 13 HP, Shortsword/Shortbow +5, 30 ft)"),
    ("zombie", "Zombie (AC 8, 15 HP, Slam +3, Undead Fortitude, 20 ft)"),
)

GLYPH_DAMAGE_TYPES: tuple[str, ...] = (
    "acid",
    "cold",
    "fire",
    "lightning",
    "thunder",
)

MAJOR_IMAGE_FORMS: tuple[tuple[str, str], ...] = (
    ("spectral_guardian", "Armored Sentinel (20-ft Cube multisensory illusion)"),
    ("crumbling_wall", "Stone Wall & Torchsmoke (20-ft Cube multisensory illusion)"),
    ("roaring_drake", "Roaring Winged Drake (20-ft Cube with sound, heat & scent)"),
)

CURSE_CONDITIONS: frozenset[str] = frozenset({
    "bestow_curse",
    "cursed",
    "cursed_attunement",
    "hexed",
})

# Gas/fog areas dispersed by Wind Wall (SRD 5.2 p. 174).
WIND_WALL_DISPERSABLE_AREAS: frozenset[str] = frozenset({
    "fog_cloud",
    "stinking_cloud",
})

# Plant Difficult Terrain areas cleared by Speak with Plants (SRD 5.2 p. 164).
PLANT_TERRAIN_AREAS: frozenset[str] = frozenset({
    "entangle",
    "plant_growth",
})

# ---------------------------------------------------------------------------
# Slot helpers (seamlessly support slots 3..6 pre- and post-merge with c5-spine)
# ---------------------------------------------------------------------------

def available_l3_plus_ranks(unit: Unit, min_level: int = 3) -> list[int]:
    """Return sorted available spell slot ranks in [min_level..6] on `unit`.

    Uses `getattr(unit, f'spell_slots_{r}', 0)` so it works identically both
    before and after `c5-spine` adds `spell_slots_4..6` to `models.Unit`.
    """
    lo = max(1, int(min_level))
    return [r for r in range(lo, 7) if int(getattr(unit, f"spell_slots_{r}", 0) or 0) > 0]


def spend_l3_plus_slot(
    unit: Unit,
    min_level: int = 3,
    requested_rank: int | None = None,
) -> int:
    """Decrement a slot of `requested_rank` (or lowest available >= min_level) and return rank."""
    ranks = available_l3_plus_ranks(unit, min_level)
    if requested_rank is not None:
        r = int(requested_rank)
        if r < min_level:
            raise ValueError(f"Spell requires at least a Level {min_level} slot.")
        if r not in ranks:
            raise ValueError(f"No Level {r} spell slots remaining.")
        setattr(unit, f"spell_slots_{r}", int(getattr(unit, f"spell_slots_{r}")) - 1)
        return r
    if not ranks:
        raise ValueError(f"Need a Level {min_level}+ spell slot.")
    r = ranks[0]
    setattr(unit, f"spell_slots_{r}", int(getattr(unit, f"spell_slots_{r}")) - 1)
    return r


def effective_slot_level(ability, default_min: int = 3) -> int:
    """Resolve effective slot level for an AbilityDef (respects paid_slot_level upcasting)."""
    paid = getattr(ability, "paid_slot_level", None)
    base = int(getattr(ability, "slot_level", default_min) or default_min)
    return max(default_min, int(paid) if paid is not None else base)


def can_cast_l3_ritual(
    unit: Unit,
    spell_id: str,
    record: CharacterRecord | None = None,
) -> bool:
    """Spellcasting → Rituals (p. 104) & Wizard → Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf."""
    if spell_id not in L3_REMAINING_RITUAL_SPELLS:
        return False
    if spell_id in (unit.granted_abilities or []):
        return True
    if unit.class_kit == "wizard":
        sel = unit.spell_selection or (record.spell_selection if record is not None else None)
        if sel is not None:
            return spell_id in (sel.spellbook or []) or spell_id in (sel.savant or [])
    return False


# ---------------------------------------------------------------------------
# Pure Geometry Helpers (1 square = 5 feet, world XZ grid)
# ---------------------------------------------------------------------------

def conjure_animals_pack_cells(origin: tuple[int, int], grid) -> list[tuple[int, int]]:
    """Large (2×2) spectral pack footprint anchored at `origin` inside `grid` (SRD p. 117)."""
    x0 = max(0, min(grid.width - 2, origin[0]))
    y0 = max(0, min(grid.height - 2, origin[1]))
    return [
        (x0 + ox, y0 + oy)
        for ox in range(2)
        for oy in range(2)
        if 0 <= x0 + ox < grid.width and 0 <= y0 + oy < grid.height
    ]


def conjure_animals_threat_cells(
    pack_cells: Iterable[tuple[int, int]], grid
) -> list[tuple[int, int]]:
    """Cells within 10 feet (2 squares) of the Large spectral pack (SRD p. 117–118)."""
    pcells = list(pack_cells)
    if not pcells:
        return []
    out: list[tuple[int, int]] = []
    for x in range(grid.width):
        for y in range(grid.height):
            if min(chebyshev_distance((x, y), pc) for pc in pcells) <= 2:
                out.append((x, y))
    return out


def conjure_animals_valid_origins(
    caster: Unit,
    grid,
    occupied: set[tuple[int, int]],
    *,
    anchor: tuple[int, int] | None = None,
    range_squares: int = 12,
) -> list[tuple[int, int]]:
    """Unoccupied 2×2 origins within `range_squares` of `anchor` (default: caster, 60 ft = 12 sq)."""
    ref = anchor if anchor is not None else (caster.position.x, caster.position.y)
    origins: list[tuple[int, int]] = []
    for x in range(max(0, grid.width - 1)):
        for y in range(max(0, grid.height - 1)):
            cells = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if any(not grid.is_walkable(cx, cy, occupied) for cx, cy in cells):
                continue
            if min(chebyshev_distance(ref, cell) for cell in cells) <= range_squares:
                origins.append((x, y))
    return origins


def wind_wall_cells(
    center: tuple[int, int],
    orientation: str,
    grid,
    *,
    length_squares: int = 10,
) -> list[tuple[int, int]]:
    """50-ft (10-square) × 5-ft continuous Wind Wall centered on `center` (SRD p. 174)."""
    cx, cy = center
    deltas = {
        "east_west": (1, 0),
        "north_south": (0, 1),
        "diag_ne_sw": (1, -1),
        "diag_nw_se": (1, 1),
    }
    dx, dy = deltas.get(orientation, (1, 0))
    half = length_squares // 2
    cells: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for step in range(-half, length_squares - half):
        x = cx + dx * step
        y = cy + dy * step
        if 0 <= x < grid.width and 0 <= y < grid.height and (x, y) not in seen:
            seen.add((x, y))
            cells.append((x, y))
    return cells


def wind_wall_blocks_projectile(
    attacker_xy: tuple[int, int],
    target_xy: tuple[int, int],
    wall_cells: set[tuple[int, int]],
) -> bool:
    """Return True if a ranged projectile path from attacker to target intersects `wall_cells`."""
    if not wall_cells:
        return False
    ax, ay = attacker_xy
    tx, ty = target_xy
    if (tx, ty) in wall_cells:
        return True
    steps = max(abs(tx - ax), abs(ty - ay)) * 2
    if steps <= 0:
        return False
    for i in range(1, steps + 1):
        px = int(round(ax + (tx - ax) * (i / steps)))
        py = int(round(ay + (ty - ay) * (i / steps)))
        if (px, py) == (ax, ay):
            continue
        if (px, py) in wall_cells:
            return True
    return False


def magic_circle_cells(center: tuple[int, int], grid) -> list[tuple[int, int]]:
    """10-ft-radius Cylinder (radius 2 squares) centered on `center` (SRD p. 145)."""
    return sphere_cells(center, 2, grid)


def plant_growth_cells(
    center: tuple[int, int],
    grid,
    excluded: set[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    """100-ft-radius Sphere (20 squares, clipped to grid) minus any excluded cells (SRD p. 153)."""
    excl = excluded or set()
    radius = min(20, max(grid.width, grid.height))
    return [c for c in sphere_cells(center, radius, grid) if c not in excl]


def major_image_cells(origin: tuple[int, int], grid) -> list[tuple[int, int]]:
    """20-ft Cube (4×4 grid squares) anchored at `origin` inside `grid` (SRD p. 147)."""
    return cube_cells(origin, 4, grid)


def speak_with_plants_cells(caster: Unit, grid) -> list[tuple[int, int]]:
    """30-ft Emanation (6 squares) around `caster` (SRD p. 164)."""
    return emanation_cells(caster, 6, grid)


# ---------------------------------------------------------------------------
# Animate Dead SRD 5.2 Skeleton / Zombie Allied Unit Factory
# ---------------------------------------------------------------------------

def animated_undead_count(slot_level: int) -> int:
    """Animate Dead p. 108: 1 undead at L3, +2 per slot level above 3."""
    return 1 + 2 * max(0, int(slot_level) - 3)


def animated_reassert_count(slot_level: int) -> int:
    """Animate Dead p. 108: reassert control over 4 undead at L3, +2 per slot > 3."""
    return 4 + 2 * max(0, int(slot_level) - 3)


def make_animated_undead(
    caster: Unit,
    origin: tuple[int, int],
    *,
    kind: Literal["skeleton", "zombie"] = "skeleton",
    index: int = 1,
) -> Unit:
    """Construct an exact SRD 5.2 Skeleton (p. 322) or Zombie (p. 340) controlled by `caster`."""
    is_zombie = kind == "zombie"
    sb = ZOMBIE if is_zombie else SKELETON
    atk = sb.attacks[0]
    label = f"Animated Zombie #{index}" if is_zombie else f"Animated Skeleton #{index}"
    unit = Unit(
        id=f"undead:{caster.id}:{kind}:{index}",
        name=label,
        kind="zombie" if is_zombie else "skeleton",
        controller=caster.controller,
        position=Vec3(x=origin[0], y=origin[1], z=0),
        facing=caster.facing,
        size="medium",
        footprint_w=1,
        footprint_h=1,
        class_kit="undead_minion",
        class_level=1,
        proficiency_bonus=sb.proficiency_bonus,
        strength=sb.scores[0],
        dexterity=sb.scores[1],
        constitution=sb.scores[2],
        intelligence=sb.scores[3],
        wisdom=sb.scores[4],
        charisma=sb.scores[5],
        hp=sb.hp,
        hp_max=sb.hp,
        armor_class=sb.armor_class,
        speed_feet=sb.speed_feet,
        movement_max=sb.speed_feet // 5,
        movement_remaining=sb.speed_feet // 5,
        attack_name=atk.name,
        attack_bonus=atk.bonus,
        melee_attack=atk.bonus,
        damage_dice=atk.dice,
        damage_die=atk.die,
        damage_modifier=atk.modifier,
        damage_type=atk.damage_type,
        creature_type="undead",
        stat_block=sb.id,
        damage_vulnerabilities=list(sb.vulnerabilities),
        damage_immunities=list(sb.damage_immunities),
        condition_immunities=list(sb.condition_immunities),
        darkvision_feet=sb.darkvision_feet,
        spell_modifiers={
            "animated_undead": {
                "owner_id": caster.id,
                "kind": kind,
                "commanded": True,
                "control_rounds_left": TWENTY_FOUR_HOURS_ROUNDS,
            }
        },
    )
    unit.summon_owner_id = caster.id
    unit.summon_kind = f"animate_dead_{kind}"
    return unit


def active_animated_undead(owner_id: str, units: dict[str, Unit]) -> list[Unit]:
    """Return all living animated undead controlled by `owner_id`."""
    return [
        u for u in units.values()
        if u.summon_owner_id == owner_id
        and (u.summon_kind or "").startswith("animate_dead_")
        and u.hp > 0
        and not u.dead
    ]


# ---------------------------------------------------------------------------
# No-effect hybrid refusal checks for combat bar / targeting
# ---------------------------------------------------------------------------

def has_active_curse(unit: Unit) -> bool:
    """Return True if `unit` is affected by Bestow Curse, active Modify Memory, or another removable curse."""
    if CURSE_CONDITIONS.intersection(unit.conditions):
        return True
    if unit.spell_modifiers.get("bestow_curse") or unit.spell_modifiers.get("cursed_attunement"):
        return True
    memories = unit.spell_modifiers.get("modified_memories")
    if isinstance(memories, dict) and any(
        isinstance(m, dict) and m.get("active") for m in memories.values()
    ):
        return True
    # Remove Curse also ends Geas (Geas, p. 135).
    return any(e.get("spell") in {"bestow_curse", "geas"} for e in unit.status_sources)


def l3_remaining_disabled_reason(
    caster: Unit,
    ability,
    units: Iterable[Unit],
    *,
    grid=None,
) -> str | None:
    """Combat-context truthful refusal / no-effect hybrid check for the 22 remaining L3 spells."""
    aid = ability.id
    if aid in L3_EXPLORATION_ONLY_COMBAT_REASONS:
        return L3_EXPLORATION_ONLY_COMBAT_REASONS[aid]

    unit_list = list(units)
    origin = (caster.position.x, caster.position.y)

    # Gaseous Form target cannot attack or cast spells, EXCEPT Magic action to end Gaseous Form (p. 135).
    if "gaseous_form" in caster.conditions and aid != "end_gaseous_form":
        return "You cannot cast spells while in Gaseous Form (use End Gaseous Form first)."

    # Meld into Stone: can only cast self-targeting spells or exit the stone (p. 148).
    if "melded_in_stone" in caster.conditions and aid != "exit_meld_into_stone":
        if getattr(ability, "target_filter", "") != "self":
            return "While melded into stone, you can only cast spells on yourself or Exit Stone."

    if aid == "end_gaseous_form":
        if "gaseous_form" not in caster.conditions:
            return "You are not in Gaseous Form."
        return None

    if aid == "exit_meld_into_stone":
        if "melded_in_stone" not in caster.conditions:
            return "You are not melded into stone."
        return None

    if aid == "move_conjure_animals":
        if caster.concentrating_ability != "conjure_animals" or not any(
            a.ability_id == "conjure_animals" for a in caster.area_effects
        ):
            return "Conjure Animals is not active."
        return None

    if aid == "command_undead":
        controlled = [
            u for u in unit_list
            if u.summon_owner_id == caster.id
            and (u.summon_kind or "").startswith("animate_dead_")
            and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 12
        ]
        if not controlled:
            return "No animated Undead within 60 feet to command."
        return None

    if aid == "move_major_image":
        if not any(a.ability_id == "major_image" for a in caster.area_effects):
            return "Major Image is not active."
        return None

    if aid == "blink":
        if "blink" in caster.conditions:
            return "Blink is already active on you."
        return None

    if aid == "remove_curse":
        cursed_in_reach = [
            u for u in unit_list
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 1
            and has_active_curse(u)
        ]
        if not cursed_in_reach:
            return "No cursed creature within reach."
        return None

    if aid == "water_breathing":
        allies = [
            u for u in unit_list
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 6
            and "water_breathing" not in u.conditions
        ]
        if not allies:
            return "All allies within 30 feet can already breathe underwater."
        return None

    if aid == "water_walk":
        allies = [
            u for u in unit_list
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 6
            and "water_walk" not in u.conditions
        ]
        if not allies:
            return "All allies within 30 feet already have Water Walk."
        return None

    if aid == "tongues":
        allies = [
            u for u in unit_list
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 1
            and "tongues" not in u.conditions
        ]
        if not allies:
            return "No willing creature within reach lacks Tongues."
        return None

    if aid == "nondetection":
        allies = [
            u for u in unit_list
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 1
            and "nondetection" not in u.conditions
        ]
        if not allies:
            return "No willing creature within reach lacks Nondetection."
        return None

    if aid == "gaseous_form":
        allies = [
            u for u in unit_list
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 1
            and "gaseous_form" not in u.conditions
        ]
        if not allies:
            return "No willing creature within reach to transform."
        return None

    if aid == "meld_into_stone":
        if "melded_in_stone" in caster.conditions:
            return "You are already melded into stone."
        return None

    # Check slot availability for leveled spells in this pack (using slots 3..6).
    if getattr(ability, "slot_level", 0) >= 3:
        min_req = effective_slot_level(ability, default_min=ability.slot_level)
        if not available_l3_plus_ranks(caster, min_req):
            return f"Need a Level {min_req}+ spell slot."

    return None


# ---------------------------------------------------------------------------
# Registration function for srd/abilities.py (zero-collision integration)
# ---------------------------------------------------------------------------

def install_c5_l3_remaining_abilities(abilities: dict, definition=None) -> None:
    """Register all 22 remaining Level 3 SRD 5.2 spells and their follow-up actions."""
    if definition is None:
        from srd.abilities import AbilityDef
        definition = AbilityDef

    # ---- 7 Combat / Tactical Level 3 Spells ----

    abilities["conjure_animals"] = definition(
        id="conjure_animals",
        label="Conjure Animals",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="conjure_animals",
        delivery="buff",
        save_ability="DEX",
        requires_los=True,
        description=(
            "Action. Concentration, 10 min. Conjure a Large spectral pack within 60 ft. "
            "Advantage on STR saves within 5 ft; moves 30 ft when you move. "
            "Enemies within 10 ft on move/entry/turn end make a DEX save or take 3d10 Slashing (+1d10/slot >3)."
        ),
    )
    abilities["move_conjure_animals"] = definition(
        id="move_conjure_animals",
        label="Move Spectral Pack",
        kind="spell",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="conjure_animals",
        delivery="buff",
        save_ability="DEX",
        requires_los=True,
        description=(
            "While concentrating on Conjure Animals, move your spectral pack up to 30 ft "
            "to an unoccupied Large space you can see, triggering its 10-ft DEX save."
        ),
    )
    abilities["wind_wall"] = definition(
        id="wind_wall",
        label="Wind Wall",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=ONE_MINUTE_ROUNDS,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="wind_wall",
        delivery="buff",
        save_ability="STR",
        requires_los=False,
        description=(
            "Action. Concentration, 1 min. 50-ft × 5-ft wall of strong wind within 120 ft. "
            "STR save: 4d8 Bludgeoning (half on success). Disperses fog/gas clouds, blocks Small-or-smaller "
            "flyers and gaseous creatures, and auto-deflects ordinary arrows and bolts."
        ),
    )
    abilities["blink"] = definition(
        id="blink",
        label="Blink",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=ONE_MINUTE_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="blink",
        delivery="buff",
        description=(
            "Action. 1 min (no Concentration). At the end of each turn, roll 1d6: on 4–6, "
            "vanish to the Ethereal Plane (untargetable) until the start of your next turn, "
            "returning to an unoccupied space within 10 ft."
        ),
    )
    abilities["plant_growth"] = definition(
        id="plant_growth",
        label="Plant Growth",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=150,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="plant_growth",
        delivery="buff",
        requires_los=False,
        description=(
            "Action (Overgrowth). Instantaneous, no Concentration. Plants in a 100-ft-radius Sphere "
            "within 150 ft become densely overgrown: moving costs 4 ft per 1 ft (4× cost), with exclusion option."
        ),
    )
    abilities["animate_dead"] = definition(
        id="animate_dead",
        label="Animate Dead",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=TWENTY_FOUR_HOURS_ROUNDS,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="animate_dead",
        delivery="buff",
        requires_los=True,
        description=(
            "Raise a Skeleton or Zombie within 10 ft under your control for 24 hours "
            "(+2 Undead per slot level above 3). Use a Bonus Action to mentally command them within 60 ft."
        ),
    )
    abilities["command_undead"] = definition(
        id="command_undead",
        label="Command Undead",
        kind="spell",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="animate_dead",
        delivery="buff",
        description=(
            "Bonus Action. Mentally command your animated Skeletons and Zombies within 60 ft "
            "so they act freely on their turns instead of taking the Dodge action."
        ),
    )
    abilities["magic_circle"] = definition(
        id="magic_circle",
        label="Magic Circle",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="magic_circle",
        delivery="buff",
        save_ability="CHA",
        requires_los=True,
        description=(
            "10-ft-radius Cylinder within 10 ft for 1 hour (+1 hr/slot >3) against chosen Celestial, "
            "Elemental, Fey, Fiend, or Undead: bars nonmagical entry (CHA save vs teleport), imposes "
            "Disadvantage on attacks across the ward, and blocks Charmed/Frightened/possession. Reversible."
        ),
    )
    abilities["gaseous_form"] = definition(
        id="gaseous_form",
        label="Gaseous Form",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="gaseous_form",
        delivery="buff",
        description=(
            "Action. Concentration, 1 hr. Touched willing creature becomes mist: Fly 10 ft (hover), "
            "Resistance to B/P/S, Immunity to Prone, Advantage on STR/DEX/CON saves; cannot attack, "
            "cast spells, or manipulate objects (+1 creature per slot >3)."
        ),
    )
    abilities["end_gaseous_form"] = definition(
        id="end_gaseous_form",
        label="End Gaseous Form",
        kind="spell",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="gaseous_form",
        delivery="buff",
        description="Magic Action. End Gaseous Form on yourself and resume your solid form.",
    )

    # ---- 15 Exploration / Utility / Ritual Level 3 Spells ----

    abilities["remove_curse"] = definition(
        id="remove_curse",
        label="Remove Curse",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="remove_curse",
        delivery="buff",
        description=(
            "Action. Touch. Ends all curses affecting one creature (including Bestow Curse) "
            "or breaks Attunement to a cursed magic item."
        ),
    )
    abilities["water_breathing"] = definition(
        id="water_breathing",
        label="Water Breathing",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=TWENTY_FOUR_HOURS_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="water_breathing",
        delivery="buff",
        description=(
            "Action or Ritual. 24 hours. Up to 10 willing creatures within 30 ft can breathe "
            "underwater while retaining normal respiration."
        ),
    )
    abilities["water_walk"] = definition(
        id="water_walk",
        label="Water Walk",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="water_walk",
        delivery="buff",
        description=(
            "Action or Ritual. 1 hour. Up to 10 willing creatures within 30 ft can move across "
            "liquid surfaces (water, mud, acid, snow, quicksand, lava) as if solid ground."
        ),
    )
    abilities["tiny_hut"] = definition(
        id="tiny_hut",
        label="Tiny Hut",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=EIGHT_HOURS_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="tiny_hut",
        delivery="buff",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["tiny_hut"],
        description=(
            "1 minute or Ritual. 8 hours. Stationary 10-ft Emanation dome around you barring "
            "outsiders, objects, and spells of level 3 or lower. Comfortable shelter for rests."
        ),
    )
    abilities["speak_with_dead"] = definition(
        id="speak_with_dead",
        label="Speak with Dead",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="speak_with_dead",
        delivery="sound",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["speak_with_dead"],
        description=(
            "Action. 10 min. Pose up to five questions to a non-Undead corpse with a mouth within 10 ft "
            "(10-day cooldown per corpse)."
        ),
    )
    abilities["speak_with_plants"] = definition(
        id="speak_with_plants",
        label="Speak with Plants",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="speak_with_plants",
        delivery="buff",
        description=(
            "Action. 10 min. Imbue plants in a 30-ft Emanation with sentience to question them, "
            "clear plant-based Difficult Terrain (Entangle / Plant Growth), or create plant Difficult Terrain."
        ),
    )
    abilities["sending"] = definition(
        id="sending",
        label="Sending",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="sending",
        delivery="sound",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["sending"],
        description=(
            "Action. Unlimited range. Send a telepathic message of 25 words or fewer to a familiar "
            "creature across any distance (5% failure across planes) and receive an immediate reply."
        ),
    )
    abilities["tongues"] = definition(
        id="tongues",
        label="Tongues",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="tongues",
        delivery="buff",
        description=(
            "Action. Touch, 1 hour. Target understands any spoken or signed language it hears or sees, "
            "and any creature that knows at least one language understands its speech or signing."
        ),
    )
    abilities["clairvoyance"] = definition(
        id="clairvoyance",
        label="Clairvoyance",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=5280,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="clairvoyance",
        delivery="buff",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["clairvoyance"],
        description=(
            "10 minutes. Concentration, 10 min. Create an Invisible seeing or hearing sensor up to 1 mile "
            "away in a familiar or obvious location (Bonus Action switches sense; 100+ gp focus)."
        ),
    )
    abilities["major_image"] = definition(
        id="major_image",
        label="Major Image",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="major_image",
        delivery="buff",
        requires_los=True,
        description=(
            "Action. Concentration, 10 min (L4+: no Concentration, until dispelled). 20-ft Cube multisensory "
            "illusion within 120 ft (sounds, smells, temperature). Study Investigation vs Save DC or physical contact reveals it."
        ),
    )
    abilities["move_major_image"] = definition(
        id="move_major_image",
        label="Move Major Image",
        kind="spell",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="major_image",
        delivery="buff",
        requires_los=True,
        description="Magic Action. Move your active Major Image (20-ft Cube) to another spot within 120 ft.",
    )
    abilities["meld_into_stone"] = definition(
        id="meld_into_stone",
        label="Meld into Stone",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=EIGHT_HOURS_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="meld_into_stone",
        delivery="buff",
        description=(
            "Action or Ritual. 8 hours. Merge yourself and gear into touched stone: undetectable by "
            "nonmagical senses, Disadvantage on hearing outside, self-spells only, exit with 5 ft movement."
        ),
    )
    abilities["exit_meld_into_stone"] = definition(
        id="exit_meld_into_stone",
        label="Exit Stone",
        kind="spell",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="meld_into_stone",
        delivery="buff",
        description="Spend 5 feet of movement to step back out of the stone, ending Meld into Stone.",
    )
    abilities["nondetection"] = definition(
        id="nondetection",
        label="Nondetection",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=EIGHT_HOURS_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="nondetection",
        delivery="buff",
        description=(
            "Action. Touch, 8 hours (25+ gp diamond dust consumed). Hide a willing creature, place, "
            "or object from Divination spells and magical scrying sensors."
        ),
    )
    abilities["phantom_steed"] = definition(
        id="phantom_steed",
        label="Phantom Steed",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="phantom_steed",
        delivery="buff",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["phantom_steed"],
        description=(
            "1 minute or Ritual. 1 hour. Summon a Large quasi-real steed (Speed 100 ft, 13 mph). "
            "Vanishes early if it takes any damage."
        ),
    )
    abilities["create_food_and_water"] = definition(
        id="create_food_and_water",
        label="Create Food and Water",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="create_food_and_water",
        delivery="buff",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["create_food_and_water"],
        description=(
            "Action. Instantaneous. Create 45 lb of nourishing food (spoils after 24 hr) and "
            "30 gallons of fresh water within 30 ft."
        ),
    )
    abilities["glyph_of_warding"] = definition(
        id="glyph_of_warding",
        label="Glyph of Warding",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="glyph_of_warding",
        delivery="buff",
        save_ability="DEX",
        disabled_reason=L3_EXPLORATION_ONLY_COMBAT_REASONS["glyph_of_warding"],
        description=(
            "1 hour (200+ gp diamond dust consumed). Inscribe an Explosive Rune (20-ft Sphere, DEX save "
            "5d8 Acid/Cold/Fire/Lightning/Thunder +1d8/slot >3) or a Spell Glyph storing a spell of level <= slot."
        ),
    )
