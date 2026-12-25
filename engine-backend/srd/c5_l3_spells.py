"""C5 Level 3 spells — pure SRD 5.2 rules, geometry, and ability catalog.

Canonical source: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
- Beacon of Hope (p. 112)
- Bestow Curse (p. 112–113)
- Call Lightning (p. 114)
- Counterspell (p. 120)
- Daylight (p. 122)
- Dispel Magic (p. 124)
- Haste (p. 139)
- Hypnotic Pattern (p. 141)
- Lightning Bolt (p. 144)
- Protection from Energy (p. 157)
- Sleet Storm (p. 163)
- Slow (p. 163)
- Spirit Guardians (p. 164–165)
- Stinking Cloud (p. 165)
- Vampiric Touch (p. 171)
"""
from __future__ import annotations

import math

from models import Unit, Vec2


C5_L3_SPELLS: frozenset[str] = frozenset({
    "beacon_of_hope",
    "bestow_curse",
    "call_lightning",
    "counterspell",
    "daylight",
    "dispel_magic",
    "haste",
    "hypnotic_pattern",
    "lightning_bolt",
    "protection_from_energy",
    "sleet_storm",
    "slow",
    "spirit_guardians",
    "stinking_cloud",
    "vampiric_touch",
})

C5_L3_FOLLOWUPS: frozenset[str] = frozenset({
    "call_lightning_bolt",
    "vampiric_touch_strike",
    "shake_awake",
})

C5_L3_AREAS: frozenset[str] = frozenset({
    "lightning_bolt",
    "hypnotic_pattern",
    "sleet_storm",
    "stinking_cloud",
    "call_lightning",
    "call_lightning_bolt",
    "slow",
    "daylight",
    "find_steed",
    "steed_fey_step",
})

PROTECTION_ENERGY_TYPES: tuple[str, ...] = (
    "acid", "cold", "fire", "lightning", "thunder",
)

SPIRIT_GUARDIANS_TYPES: tuple[str, ...] = ("radiant", "necrotic")

BESTOW_CURSE_MODES: tuple[tuple[str, str], ...] = (
    ("attack", "Attack Disadvantage (vs you)"),
    ("damage", "Extra +1d8 Necrotic on your hits"),
    ("action", "WIS save each turn or forced Dodge"),
    ("ability_STR", "Disadvantage on Strength checks & saves"),
    ("ability_DEX", "Disadvantage on Dexterity checks & saves"),
    ("ability_CON", "Disadvantage on Constitution checks & saves"),
    ("ability_WIS", "Disadvantage on Wisdom checks & saves"),
)

# Persistent area spells whose areas can be dispelled by Dispel Magic (level <= 3).
DISPELLABLE_AREA_SPELLS: frozenset[str] = frozenset({
    "fog_cloud", "entangle", "web", "silence", "spike_growth", "flaming_sphere",
    "gust_of_wind", "moonbeam", "grease", "darkness", "dancing_lights",
    "minor_illusion", "silent_image", "sleet_storm", "stinking_cloud",
    "spirit_guardians", "daylight", "wall_of_thorns",
})

# Conditions / buff statuses that represent ongoing <= L3 spells removable by Dispel Magic.
DISPELLABLE_STATUS_CONDITIONS: frozenset[str] = frozenset({
    "blessed", "shield_of_faith", "mage_armor", "barkskin", "blur", "magic_weapon",
    "invisible", "see_invisibility", "mirror_image", "protection_from_poison",
    "protection_from_evil_and_good", "warding_bond", "pass_without_trace",
    "enhance_ability", "enlarged", "reduced", "bane", "divine_favor",
    "expeditious_retreat", "longstrider", "sanctuary", "darkvision",
    "spider_climb", "levitated", "jump_spell", "enfeebled", "faerie_fire",
    "hold_person", "hideous_laughter", "charmed", "frightened", "blinded",
    "deafened", "entangled", "restrained", "hasted", "slowed", "beacon_of_hope",
    "protection_from_energy", "bestow_curse", "hypnotic_pattern", "flying",
    "spirit_guardians", "vampiric_touch", "call_lightning", "calm_emotions",
    "aid", "heroism", "shield",
    "eyebite_asleep", "eyebite_panicked", "eyebite_sickened",
})


def sphere_cells(center: tuple[int, int], radius_squares: int, grid) -> list[tuple[int, int]]:
    """Grid cells within Euclidean sphere radius (grid-adapted circle)."""
    cx, cy = center
    cells: list[tuple[int, int]] = []
    for x in range(max(0, cx - radius_squares), min(grid.width, cx + radius_squares + 1)):
        for y in range(max(0, cy - radius_squares), min(grid.height, cy + radius_squares + 1)):
            if math.hypot(x - cx, y - cy) <= radius_squares + 1e-9:
                cells.append((x, y))
    return cells


def cube_cells(origin: tuple[int, int], side_squares: int, grid) -> list[tuple[int, int]]:
    """Cube of side_squares centered/anchored cleanly inside the grid."""
    cx, cy = origin
    half_lo = (side_squares - 1) // 2
    x0 = max(0, min(grid.width - side_squares, cx - half_lo))
    y0 = max(0, min(grid.height - side_squares, cy - half_lo))
    x1 = min(grid.width, x0 + side_squares)
    y1 = min(grid.height, y0 + side_squares)
    return [(x, y) for x in range(x0, x1) for y in range(y0, y1)]


def line_cells(origin: tuple[int, int], toward: tuple[int, int], length_squares: int, grid) -> list[tuple[int, int]]:
    """5-ft wide Line extending `length_squares` from `origin` toward `toward` (excluding origin)."""
    ox, oy = origin
    tx, ty = toward
    dx = tx - ox
    dy = ty - oy
    if dx == 0 and dy == 0:
        return []
    dist = max(abs(dx), abs(dy))
    sx = dx / dist
    sy = dy / dist
    cells: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for step in range(1, length_squares + 1):
        cx = int(round(ox + sx * step))
        cy = int(round(oy + sy * step))
        if not (0 <= cx < grid.width and 0 <= cy < grid.height):
            break
        if grid.is_opaque(cx, cy) if hasattr(grid, "is_opaque") else (cx, cy) in getattr(grid, "blocked", set()):
            break
        if (cx, cy) not in seen and (cx, cy) != origin:
            seen.add((cx, cy))
            cells.append((cx, cy))
    return cells


def emanation_cells(caster: Unit, radius_squares: int, grid) -> list[tuple[int, int]]:
    """Emanation (SRD p. 181): every cell within Euclidean `radius_squares` of any occupied cell of caster."""
    occupied = set(caster.occupied_cells())
    cells: list[tuple[int, int]] = []
    for x in range(grid.width):
        for y in range(grid.height):
            if min(math.hypot(x - ox, y - oy) for ox, oy in occupied) <= radius_squares + 1e-9:
                cells.append((x, y))
    return cells


def bolt_cells(center: tuple[int, int], grid) -> list[tuple[int, int]]:
    """Call Lightning p. 114: each creature within 5 feet (1 square) of the target point."""
    return sphere_cells(center, 1, grid)


def install_c5_l3_spells(abilities: dict, definition) -> None:
    """Register all 15 iconic C5 Level 3 spells and their follow-up actions."""
    abilities["spirit_guardians"] = definition(
        id="spirit_guardians",
        label="Spirit Guardians",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="spirit_guardians",
        delivery="buff",
        save_ability="WIS",
        description="Action. Concentration, 10 min. 15-ft Emanation follows you (allies unaffected). Enemies inside have half Speed and make a Wisdom save on entry or turn end: 3d8 Radiant or Necrotic damage, half on success.",
    )
    abilities["lightning_bolt"] = definition(
        id="lightning_bolt",
        label="Lightning Bolt",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=100,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="lightning_bolt",
        delivery="projectile",
        save_ability="DEX",
        requires_los=False,
        description="Action. 100-ft × 5-ft Line from you. Each creature in the line makes a Dexterity save: 8d6 Lightning damage, half on success.",
    )
    abilities["hypnotic_pattern"] = definition(
        id="hypnotic_pattern",
        label="Hypnotic Pattern",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="hypnotic_pattern",
        delivery="buff",
        save_ability="WIS",
        requires_los=False,
        description="Action. Concentration, 1 min. 30-ft Cube within 120 ft. Seeing creatures make a Wisdom save or become Charmed, Incapacitated, and Speed 0 until damaged or shaken awake.",
    )
    abilities["shake_awake"] = definition(
        id="shake_awake",
        label="Shake Awake",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally",
        multi_confirm=False,
        icon="hypnotic_pattern",
        delivery="buff",
        description="Action. Shake an adjacent ally out of Hypnotic Pattern's stupor or Eyebite's sleep.",
    )
    abilities["sleet_storm"] = definition(
        id="sleet_storm",
        label="Sleet Storm",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=150,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="sleet_storm",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. Concentration, 1 min. 20-ft-radius Cylinder within 150 ft. Heavily Obscured Difficult Terrain; douses exposed flames. Creatures entering or starting their turn make a Dexterity save or fall Prone and lose Concentration.",
    )
    abilities["stinking_cloud"] = definition(
        id="stinking_cloud",
        label="Stinking Cloud",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=90,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="stinking_cloud",
        delivery="buff",
        save_ability="CON",
        requires_los=False,
        description="Action. Concentration, 1 min. 20-ft-radius Heavily Obscured Sphere within 90 ft (dispersed by Gust of Wind). Creatures starting their turn inside make a Constitution save or are Poisoned until turn end and cannot take an Action or Bonus Action.",
    )
    abilities["call_lightning"] = definition(
        id="call_lightning",
        label="Call Lightning",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="call_lightning",
        delivery="projectile",
        save_ability="DEX",
        requires_los=True,
        description="Action. Concentration, 10 min. Call a lightning bolt to a point within 120 ft: creatures within 5 ft make a Dexterity save for 3d10 Lightning damage (half on success). Repeat as a Magic Action on later turns.",
    )
    abilities["call_lightning_bolt"] = definition(
        id="call_lightning_bolt",
        label="Call Lightning Bolt",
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
        icon="call_lightning",
        delivery="projectile",
        save_ability="DEX",
        requires_los=True,
        description="Magic Action (while concentrating on Call Lightning). Strike a point within 120 ft: creatures within 5 ft make a Dexterity save for 3d10 Lightning damage, half on success.",
    )
    abilities["haste"] = definition(
        id="haste",
        label="Haste",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="haste",
        delivery="buff",
        requires_seen=True,
        description="Action. Concentration, 1 min. Willing creature within 30 ft gains doubled Speed, +2 AC, Advantage on Dexterity saves, and an extra Haste Action (one attack, Dash, Disengage, Hide, or Utilize). Ending Haste causes 1 turn of Lethargy.",
    )
    abilities["counterspell"] = definition(
        id="counterspell",
        label="Counterspell",
        kind="spell",
        cost="reaction",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="counterspell",
        delivery="buff",
        save_ability="CON",
        requires_seen=True,
        description="Reaction (offered automatically when a seen enemy within 60 ft casts a V/S/M spell). Target makes a Constitution save or the spell dissipates with no effect (action wasted, slot not spent).",
    )
    abilities["slow"] = definition(
        id="slow",
        label="Slow",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="slow",
        delivery="buff",
        save_ability="WIS",
        requires_los=False,
        description="Action. Concentration, 1 min. Up to 6 enemies in a 40-ft Cube within 120 ft make a Wisdom save (repeat end of turn): half Speed, −2 AC & DEX saves, no Reactions, Action OR Bonus Action only, max 1 attack per Attack action, 25% Somatic spell failure.",
    )
    abilities["dispel_magic"] = definition(
        id="dispel_magic",
        label="Dispel Magic",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="dispel_magic",
        delivery="buff",
        description="Action. Choose a creature within 120 ft. Automatically ends ongoing spells of level 3 or lower on the target (including Concentration and enemy persistent areas cast by it).",
    )
    abilities["vampiric_touch"] = definition(
        id="vampiric_touch",
        label="Vampiric Touch",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="vampiric_touch",
        delivery="projectile",
        description="Action. Concentration, 1 min. Melee spell attack: 3d6 Necrotic damage and regain Hit Points equal to half the Necrotic damage dealt. Repeat as a Magic Action on later turns.",
    )
    abilities["vampiric_touch_strike"] = definition(
        id="vampiric_touch_strike",
        label="Vampiric Touch (Strike)",
        kind="spell",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="vampiric_touch",
        delivery="projectile",
        description="Magic Action (while concentrating on Vampiric Touch). Melee spell attack: 3d6 Necrotic damage and regain half as Hit Points.",
    )
    abilities["beacon_of_hope"] = definition(
        id="beacon_of_hope",
        label="Beacon of Hope",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="beacon_of_hope",
        delivery="buff",
        description="Action. Concentration, 1 min. You and allies within 30 ft have Advantage on Wisdom saves and Death Saving Throws, and regain the maximum Hit Points possible from any healing.",
    )
    abilities["protection_from_energy"] = definition(
        id="protection_from_energy",
        label="Protection from Energy",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="protection_from_energy",
        delivery="buff",
        description="Action. Concentration, 1 hr. Touch a willing creature to grant Resistance to Acid, Cold, Fire, Lightning, or Thunder damage.",
    )
    abilities["daylight"] = definition(
        id="daylight",
        label="Daylight",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=False,
        duration_rounds=600,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="daylight",
        delivery="buff",
        requires_los=False,
        description="Action. 1 hour (no Concentration). Sunlight fills a 60-ft-radius Sphere from a point within 60 ft (Bright Light + 60-ft Dim Light) and dispels magical Darkness of level 3 or lower.",
    )
    abilities["bestow_curse"] = definition(
        id="bestow_curse",
        label="Bestow Curse",
        kind="spell",
        cost="action",
        slot_level=3,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="bestow_curse",
        delivery="buff",
        save_ability="WIS",
        description="Action. Concentration, 1 min. Touch a creature (Wisdom save): impose Disadvantage on checks/saves of one ability, Disadvantage on attacks vs you, WIS save each turn or forced Dodge, or +1d8 Necrotic on your hits.",
    )
