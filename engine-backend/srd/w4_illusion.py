"""W4 Batch E — Sensory & Illusion Utility (4 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Disguise Self p. 124, Elementalism p. 127,
Minor Illusion pp. 149–150, Silent Image p. 162), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.
"""

from __future__ import annotations

from los import has_los
from models import AreaEffect, Unit, Vec2

W4_BATCH_E_SPELLS: frozenset[str] = frozenset({
    "elementalism",
    "minor_illusion",
    "disguise_self",
    "silent_image",
})

W4_BATCH_E_FOLLOWUPS: frozenset[str] = frozenset({
    "move_silent_image",
})

W4_BATCH_E_AREAS: frozenset[str] = frozenset({
    "minor_illusion",
    "silent_image",
    "move_silent_image",
})

# Durations in 6-second rounds (SRD 5.2 pp. 124, 127, 149, 162).
ONE_MINUTE_ROUNDS = 10     # Minor Illusion (1 min, no Concentration)
TEN_MINUTES_ROUNDS = 100   # Silent Image (Concentration, up to 10 min)
ONE_HOUR_ROUNDS = 600      # Disguise Self (1 hr, no Conc) & Sculpt Element (1 hr)

# Truthful combat disabled reason (No-effect hybrid rule — no SRD combat roll).
DISGUISE_SELF_COMBAT_REASON = "Cast outside combat to disguise your appearance."

# Elementalism (SRD 5.2 p. 127) — 5 canonical modes.
ELEMENTALISM_MODES: tuple[tuple[str, str, str], ...] = (
    (
        "beckon_air",
        "Beckon Air — 5-ft breeze (ripples cloth, stirs dust, closes unheld doors)",
        "summons a brisk 5-ft breeze that stirs dust, ripples cloaks, and swings an unheld shutter or door shut.",
    ),
    (
        "beckon_earth",
        "Beckon Earth — shroud of dust/sand or handwritten trail word",
        "raises a thin shroud of dust and sand across a 5-ft square and traces a clear handwritten sign in the grit.",
    ),
    (
        "beckon_fire",
        "Beckon Fire — harmless embers & scented smoke (lights torches/lamps; lingers 1 min)",
        "conjures a thin cloud of harmless colored embers and scented smoke whose scent lingers for 1 minute.",
    ),
    (
        "beckon_water",
        "Beckon Water — cool mist spray or 1 cup of clean water (evaporates in 1 min)",
        "mists the air with a cool spray and conjures a cup of clean water that evaporates after 1 minute.",
    ),
    (
        "sculpt_element",
        "Sculpt Element — crude 1-ft shape in earth/fire/smoke/water (1 hour)",
        "shapes a 1-ft-cube swirl of dust, mist, and embers into a crude marker figure that holds its form for 1 hour.",
    ),
)

# Minor Illusion (SRD 5.2 pp. 149–150) — Sound or 5-ft Cube Image.
MINOR_ILLUSION_MODES: tuple[tuple[str, str, str], ...] = (
    (
        "image",
        "Image — stationary 5-ft Cube illusory object (crate, boulder, or screen)",
        "illusory 5-ft crate and shadowed cover",
    ),
    (
        "sound",
        "Sound — whispered voices, footsteps, or sudden distraction",
        "illusory distant footsteps and sharp tapping",
    ),
)

# Disguise Self (SRD 5.2 p. 124) — same limb arrangement, ±1 ft height, 1 hour.
DISGUISE_SELF_PERSONAS: tuple[tuple[str, str, str], ...] = (
    (
        "villager",
        "Local Villager / Millhand (plain woolens, mud-spattered boots)",
        "a weathered local villager in plain woolens and mud-spattered boots",
    ),
    (
        "merchant",
        "Traveling Peddler / Clerk (travel cloak, satchel, brass clasp)",
        "a dusty traveling peddler with a heavy cloak and merchant's satchel",
    ),
    (
        "watch_guard",
        "Armed Watch / Patrolman (drab tabard and iron-rimmed cloak)",
        "a gruff watch patrolman in a plain iron-rimmed cloak and worn tabard",
    ),
    (
        "pilgrim",
        "Hooded Pilgrim / Traveler (simple cowl and ash-gray mantle)",
        "a quiet hooded pilgrim wrapped in an ash-gray traveling mantle",
    ),
)

# Silent Image (SRD 5.2 p. 162) — purely visual 15-ft Cube (3x3 tiles), Conc 10 min.
SILENT_IMAGE_FORMS: tuple[tuple[str, str, str], ...] = (
    (
        "stone_screen",
        "Illusory Stone Wall / Mist Screen (15-ft Cube visual cover)",
        "a seamless 15-ft wall of damp stone and drifting mist",
    ),
    (
        "phantom_sentinel",
        "Silent Armored Sentinel / Apparition (15-ft Cube phantom)",
        "a towering silent phantom sentinel standing watch",
    ),
    (
        "barricade",
        "Illusory Stacked Crates & Barricade (15-ft Cube cover)",
        "a stacked timber barricade and heap of weathered crates",
    ),
)


def is_disguise_self_active(unit: Unit) -> bool:
    return "disguise_self" in unit.conditions or any(
        e.get("spell") == "disguise_self" for e in unit.status_sources
    )


def is_silent_image_active(unit: Unit) -> bool:
    return (
        "silent_image" in unit.conditions
        or unit.concentrating_ability == "silent_image"
        or any(a.ability_id == "silent_image" for a in unit.area_effects)
    )


def silent_image_area_for(caster: Unit) -> AreaEffect | None:
    if caster.concentrating_ability != "silent_image":
        return None
    return next((a for a in caster.area_effects if a.ability_id == "silent_image"), None)


def minor_illusion_area_for(caster: Unit) -> AreaEffect | None:
    return next((a for a in caster.area_effects if a.ability_id == "minor_illusion"), None)


def minor_illusion_cells(
    origin: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
) -> list[Vec2]:
    """Minor Illusion pp. 149–150: single 5-ft Cube (1 tile) at origin."""
    ox, oy = origin
    if 0 <= ox < width and 0 <= oy < height and (ox, oy) not in blockers:
        return [Vec2(x=ox, y=oy)]
    return []


def silent_image_cells(
    origin: tuple[int, int],
    *,
    width: int,
    height: int,
    blockers: set[tuple[int, int]],
) -> list[Vec2]:
    """Silent Image p. 162: 15-ft Cube (3x3 tiles) centered on origin."""
    ox, oy = origin
    cells: list[Vec2] = []
    for x in range(max(0, ox - 1), min(width, ox + 2)):
        for y in range(max(0, oy - 1), min(height, oy + 2)):
            if (x, y) not in blockers and ((x, y) == origin or has_los(origin, (x, y), blockers)):
                cells.append(Vec2(x=x, y=y))
    return cells


def install(catalog: dict, cls) -> None:
    """Register all 4 W4 Batch E sensory & illusion spells plus Move Silent Image."""
    catalog["elementalism"] = cls(
        id="elementalism",
        label="Elementalism",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="elementalism",
        delivery="buff",
        description=(
            "Action. 30 ft. Exert minor control over air, earth, fire (lights held "
            "torches/lamps and creates scented smoke), water (cool mist or 1 cup of "
            "clean water), or sculpt a crude 1-ft elemental shape for 1 hour."
        ),
        requires_los=False,
    )
    catalog["minor_illusion"] = cls(
        id="minor_illusion",
        label="Minor Illusion",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=ONE_MINUTE_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="minor_illusion",
        delivery="buff",
        description=(
            "Action. 30 ft (S, M — non-Verbal; 1 minute, no Concentration). Create an "
            "illusory sound or a stationary 5-ft-Cube object blocking sight until "
            "physically touched or discerned (Study: Investigation vs Spell Save DC)."
        ),
        requires_los=True,
    )
    catalog["disguise_self"] = cls(
        id="disguise_self",
        label="Disguise Self",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="disguise_self",
        delivery="buff",
        description=(
            "Action. Self (1 hour, no Concentration). Visually disguise yourself and "
            "your belongings (±1 ft height, same limbs). Fails physical inspection; "
            "creatures must take the Study action (Investigation vs Spell Save DC) to discern."
        ),
        requires_los=False,
    )
    catalog["silent_image"] = cls(
        id="silent_image",
        label="Silent Image",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="silent_image",
        delivery="buff",
        description=(
            "Action. 60 ft (15-ft Cube; Concentration, up to 10 minutes). Create a "
            "purely visual illusion blocking sight until physically touched or discerned "
            "(Study: Investigation vs Spell Save DC). Move it within range as a Magic action."
        ),
        requires_los=True,
    )
    catalog["move_silent_image"] = cls(
        id="move_silent_image",
        label="Move Silent Image",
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
        icon="silent_image",
        delivery="buff",
        description=(
            "Magic action. Move your active Silent Image (15-ft Cube) to any visible "
            "spot within 60 ft without spending a spell slot."
        ),
        requires_los=True,
    )
