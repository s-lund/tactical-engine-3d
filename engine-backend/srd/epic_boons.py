"""SRD 5.2 Epic Boon Feats (Prerequisite: Level 19+, ability score cap 30).

Canonical source: Feats → Epic Boon Feats (p. 88), Rules Glossary →
D20 Test (p. 180), Darkness (p. 180), Dim Light (p. 181), Invisible (p. 184),
Teleportation (p. 190), Truesight (p. 192), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE.

All 7 printed SRD 5.2 Epic Boons (non-repeatable, p. 87–88):
  1. Boon of Combat Prowess      (`boon_of_combat_prowess`)
  2. Boon of Dimensional Travel  (`boon_of_dimensional_travel`)
  3. Boon of Fate                (`boon_of_fate`)
  4. Boon of Irresistible Offense (`boon_of_irresistible_offense`)
  5. Boon of Spell Recall        (`boon_of_spell_recall`)
  6. Boon of the Night Spirit    (`boon_of_the_night_spirit`)
  7. Boon of Truesight           (`boon_of_truesight`)

Pure rules module: zero top-level imports from `game*` modules so unit tests
and mixins share one authoritative source of truth.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal

from models import Unit, Vec2
from srd.classes import kit_of_kind
from srd.dice import Dice
from srd.feature_rules import has_feat, incapacitated
from srd.grapple import distance as footprint_distance

# ---------------------------------------------------------------------------
# Catalog & Prerequisites (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

ALL_SIX_ABILITIES: tuple[str, ...] = (
    "strength",
    "dexterity",
    "constitution",
    "intelligence",
    "wisdom",
    "charisma",
)

# Classes possessing the Spellcasting feature (Warlock has Pact Magic, NOT Spellcasting;
# SRD 5.2 pp. 70–72, p. 88).
SPELLCASTING_FEATURE_CLASSES: frozenset[str] = frozenset({
    "bard",
    "cleric",
    "druid",
    "paladin",
    "ranger",
    "sorcerer",
    "wizard",
})

# feat_id -> (display_label, allowed_abilities, requires_spellcasting_feature)
EPIC_BOON_SPECS: dict[str, tuple[str, tuple[str, ...], bool]] = {
    "boon_of_combat_prowess": ("Boon of Combat Prowess", ALL_SIX_ABILITIES, False),
    "boon_of_dimensional_travel": ("Boon of Dimensional Travel", ALL_SIX_ABILITIES, False),
    "boon_of_fate": ("Boon of Fate", ALL_SIX_ABILITIES, False),
    "boon_of_irresistible_offense": (
        "Boon of Irresistible Offense",
        ("strength", "dexterity"),
        False,
    ),
    "boon_of_spell_recall": (
        "Boon of Spell Recall",
        ("intelligence", "wisdom", "charisma"),
        True,
    ),
    "boon_of_the_night_spirit": ("Boon of the Night Spirit", ALL_SIX_ABILITIES, False),
    "boon_of_truesight": ("Boon of Truesight", ALL_SIX_ABILITIES, False),
}

EPIC_BOON_IDS: frozenset[str] = frozenset(EPIC_BOON_SPECS)
EPIC_BOON_LABEL_TO_ID: dict[str, str] = {spec[0]: fid for fid, spec in EPIC_BOON_SPECS.items()}

EPIC_BOON_SUMMARIES: dict[str, str] = {
    "boon_of_combat_prowess": "Peerless Aim: once per turn when you miss with an attack roll, you can hit instead.",
    "boon_of_dimensional_travel": "Blink Steps: immediately after taking the Attack or Magic action, teleport up to 30 ft to an unoccupied visible space.",
    "boon_of_fate": "Improve Fate: add or subtract 2d4 on a D20 Test within 60 ft (recharges on Initiative, Short Rest, or Long Rest).",
    "boon_of_irresistible_offense": "Overcome Defenses (B/P/S ignores Resistance) and Overwhelming Strike (nat 20 attack adds increased ability score damage).",
    "boon_of_spell_recall": "Free Casting: when casting a spell with a Level 1–4 slot, roll 1d4; on a match, the slot isn't expended.",
    "boon_of_the_night_spirit": "Merge with Shadows (Bonus Action Invisible in Dim/Dark until action/Bonus/Reaction) and Shadowy Form (Resistance except Psychic/Radiant in Dim/Dark).",
    "boon_of_truesight": "Truesight out to 60 feet (pierces Darkness, Invisibility, visual illusions, transformations, and sees into the Ethereal Plane).",
}

CLASS_RECOMMENDED_EPIC_BOON: dict[str, tuple[str, str]] = {
    "barbarian": ("boon_of_irresistible_offense", "strength"),
    "bard": ("boon_of_spell_recall", "charisma"),
    "cleric": ("boon_of_fate", "wisdom"),
    "druid": ("boon_of_dimensional_travel", "wisdom"),
    "fighter": ("boon_of_combat_prowess", "strength"),
    "monk": ("boon_of_irresistible_offense", "dexterity"),
    "paladin": ("boon_of_truesight", "charisma"),
    "ranger": ("boon_of_dimensional_travel", "dexterity"),
    "rogue": ("boon_of_the_night_spirit", "dexterity"),
    "sorcerer": ("boon_of_dimensional_travel", "charisma"),
    "warlock": ("boon_of_fate", "charisma"),
    "wizard": ("boon_of_spell_recall", "intelligence"),
}

# Magic-action class/item abilities that are NOT spells/cantrips (SRD 5.2 Rules Glossary → Magic [Action], p. 185).
MAGIC_ACTION_CLASS_IDS: frozenset[str] = frozenset({
    "wand_magic_missiles",
    "cast_scroll",
    "divine_spark_heal",
    "divine_spark_harm",
    "divine_spark_necrotic",
    "turn_undead",
    "preserve_life",
    "abjure_foes",
    "divine_intervention",
    "natures_sanctuary",
    "nature_magician",
    "flame_blade_attack",
    "exhale_dragon_breath",
    "alter_self_change",
    "move_moonbeam",
    "levitate_altitude",
    "lands_aid",
    "wild_companion",
    "familiar_dismiss",
    "familiar_reappear",
})

# Purely visual illusion spells whose saving throws Truesight automatically succeeds against
# (Rules Glossary → Truesight, rules/SRD_CC_v5.2.pdf p. 192).
# Mental illusions (Phantasmal Force, Phantasmal Killer, Weird) take root in the mind and are NOT excluded here.
VISUAL_ILLUSION_SPELLS: frozenset[str] = frozenset({
    "hypnotic_pattern",
    "minor_illusion",
    "silent_image",
    "major_image",
    "hallucinatory_terrain",
    "seeming",
    "programmed_illusion",
    "mislead",
})


def has_spellcasting_feature(unit: Unit) -> bool:
    """True if `unit`'s class has the Spellcasting feature (excludes Warlock Pact Magic)."""
    return kit_of_kind(unit.kind, unit.class_kit) in SPELLCASTING_FEATURE_CLASSES


def validate_epic_boon_pick(unit: Unit, level: int, boon_id: str, stat_key: str) -> None:
    """Enforce SRD 5.2 p. 88 Epic Boon prerequisites, non-repeatability, and cap 30."""
    spec = EPIC_BOON_SPECS.get(boon_id)
    if spec is None:
        raise ValueError(f"Unknown Epic Boon feat: {boon_id}")
    boon_label, allowed_abilities, needs_casting = spec
    if level < 19:
        raise ValueError(f"{boon_label} requires character level 19 or higher.")
    if has_feat(unit, boon_id):
        raise ValueError(f"{boon_label} is not repeatable and has already been taken.")
    if needs_casting and not has_spellcasting_feature(unit):
        raise ValueError(f"{boon_label} requires the Spellcasting feature.")
    if stat_key not in allowed_abilities:
        raise ValueError(f"{boon_label} cannot increase {stat_key.title()}.")
    if int(getattr(unit, stat_key, 0)) >= 30:
        raise ValueError(f"{stat_key.title()} is already at the Epic Boon maximum of 30.")


def sync_epic_boon_traits(unit: Unit) -> None:
    """Idempotently sync durable traits for all 7 Epic Boons onto `unit`."""
    if has_feat(unit, "boon_of_truesight") and "truesight_60" not in unit.senses:
        unit.senses = [*unit.senses, "truesight_60"]
    if has_feat(unit, "boon_of_the_night_spirit") and "merge_with_shadows" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "merge_with_shadows"]
    if has_feat(unit, "boon_of_dimensional_travel") and "blink_steps" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "blink_steps"]
    if has_feat(unit, "boon_of_fate") and "boon_of_fate" not in unit.feature_uses:
        unit.feature_uses["boon_of_fate"] = 1


def epic_boon_sheet_lines(unit: Unit) -> list[str]:
    """Return player-facing summary lines for every Epic Boon held by `unit`."""
    lines: list[str] = []
    for boon_id, (label, _abilities, _casting) in EPIC_BOON_SPECS.items():
        if not has_feat(unit, boon_id):
            continue
        summary = EPIC_BOON_SUMMARIES[boon_id]
        if boon_id == "boon_of_irresistible_offense":
            stat = irresistible_offense_ability(unit)
            score = int(getattr(unit, stat, 0))
            summary = (
                f"Overcome Defenses (B/P/S ignores Resistance) and Overwhelming Strike "
                f"(nat 20 attack deals +{score} {stat.title()} damage)."
            )
        lines.append(f"{label}: {summary}")
    return lines


# ---------------------------------------------------------------------------
# 1. Boon of Combat Prowess (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

def combat_prowess_ready(actor: Unit | None) -> bool:
    """True if `actor` can invoke Peerless Aim (miss → hit, once until start of next turn)."""
    return bool(
        actor is not None
        and actor.controller == "player"
        and actor.hp > 0
        and not actor.dead
        and not incapacitated(actor)
        and has_feat(actor, "boon_of_combat_prowess")
        and not actor.feature_uses.get("combat_prowess_used", 0)
    )


# ---------------------------------------------------------------------------
# 2. Boon of Dimensional Travel — Blink Steps (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

def has_boon_of_dimensional_travel(unit: Unit | None) -> bool:
    return bool(unit is not None and has_feat(unit, "boon_of_dimensional_travel"))


def is_blink_steps_magic_action(caster: Unit, ability: Any) -> bool:
    """True strictly when casting/activating `ability` spends the Magic action.

    Excludes Bonus Action spells (Misty Step, Healing Word, Quickened spells),
    Reaction spells (Shield, Counterspell, Feather Fall, Hellish Rebuke),
    Attack-action items (Grapple, Alchemist's Fire, Oil Flask), and Free actions.
    """
    if ability is None:
        return False
    if "quickened" in getattr(caster, "conditions", ()):
        return False
    if getattr(ability, "cost", "") != "action":
        return False
    aid = getattr(ability, "id", "")
    if aid in {"grapple", "alchemists_fire", "oil_flask", "blink_steps", "merge_with_shadows"}:
        return False
    if getattr(ability, "kind", "") in {"spell", "cantrip"}:
        return True
    if getattr(ability, "resource", "") == "wand_charges":
        return True
    return aid in MAGIC_ACTION_CLASS_IDS


def blink_steps_tiles(session: Any, caster: Unit) -> list[Vec2]:
    """Unoccupied visible spaces within 30 feet for Blink Steps (SRD 5.2 p. 88).

    Rules Glossary → Teleportation (p. 190): requires being able to see the
    destination (blocked by Blinded, unlit Darkness beyond senses, heavy
    obscurement / Fog Cloud / Walls, or blocked LOS) and full footprint fit.
    """
    from combat import chebyshev_distance
    from los import has_los, occluder_cells, ray_blocked

    if (
        caster.hp <= 0
        or caster.dead
        or incapacitated(caster)
        or "blinded" in caster.conditions
        or "unconscious" in caster.conditions
    ):
        return []
    origin = (caster.position.x, caster.position.y)
    occupied = session._occupied(except_unit_id=caster.id)
    occluders = occluder_cells(session.units.values(), caster.id, "")
    void_tiles = (
        set()
        if (caster.kind == "specter" or "flying" in caster.conditions)
        else set(getattr(session, "void_tiles", ()))
    )
    bs_range = blindsight_range_squares(caster)
    reach = 6  # 30 ft = 6 grid squares
    tiles: list[Vec2] = []
    for x in range(session.grid.width):
        for y in range(session.grid.height):
            dest = (x, y)
            if dest == origin or chebyshev_distance(origin, dest) > reach:
                continue
            fp = {
                (x + ox, y + oy)
                for ox in range(caster.footprint_w)
                for oy in range(caster.footprint_h)
            }
            if any(
                cx < 0
                or cy < 0
                or cx >= session.grid.width
                or cy >= session.grid.height
                or (cx, cy) in void_tiles
                or not session.grid.is_walkable(cx, cy, occupied)
                for cx, cy in fp
            ):
                continue
            # Destination must be visible to the caster.
            if dest in caster.unlit_cells or fp.issubset(caster.unlit_cells):
                continue
            in_blindsight = bs_range > 0 and chebyshev_distance(origin, dest) <= bs_range
            if not in_blindsight and dest in caster.obscured_cells:
                continue
            if not has_los(origin, dest, occluders):
                continue
            if not in_blindsight and caster.obscured_cells:
                if ray_blocked(
                    (origin[0] + 0.5, origin[1] + 0.5),
                    (dest[0] + 0.5, dest[1] + 0.5),
                    caster.obscured_cells,
                ):
                    continue
            tiles.append(Vec2(x=x, y=y))
    tiles.sort(key=lambda t: (t.x, t.y))
    return tiles


# ---------------------------------------------------------------------------
# 3. Boon of Fate — Improve Fate (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

def boon_of_fate_ready(actor: Unit | None) -> bool:
    """True if `actor` can invoke Improve Fate (±2d4 on D20 Test within 60 ft)."""
    return bool(
        actor is not None
        and actor.controller == "player"
        and actor.hp > 0
        and not actor.dead
        and not incapacitated(actor)
        and has_feat(actor, "boon_of_fate")
        and actor.feature_uses.get("boon_of_fate", 0) > 0
    )


def boon_of_fate_can_flip(
    actor: Unit | None,
    helper: Unit,
    *,
    succeeded: bool,
    total: int,
    target: int | None,
    d20: int,
    kind: str,
    critical: bool = False,
    critical_threshold: int = 20,
) -> Literal["bonus", "penalty"] | None:
    """A2 smart-prompt filter for Boon of Fate (SRD 5.2 p. 88).

    Prompts ONLY when ±2d4 (max swing 8) can flip the outcome for the player's side:
      - Ally/self failure -> "bonus" (+2d4) when `total + 8 >= target`, skipping
        automatic failures (`d20 == 0`) and natural-1 attack rolls / death saves.
      - Enemy success -> "penalty" (-2d4) when `total - 8 < target`, skipping
        automatic successes (`d20 == 0`) and critical hits (`critical` or
        `d20 >= critical_threshold` on attacks).
    """
    if actor is None or target is None or not d20:
        return None
    if not boon_of_fate_ready(helper):
        return None
    if footprint_distance(helper, actor) > 12:  # 60 feet = 12 squares
        return None
    same_side = actor.controller == helper.controller
    if same_side and not succeeded:
        if kind in {"attack", "death"} and d20 == 1:
            return None
        if total + 8 >= target:
            return "bonus"
        return None
    if not same_side and succeeded:
        if kind == "attack" and (critical or d20 >= critical_threshold):
            return None
        if total - 8 < target:
            return "penalty"
        return None
    return None


# ---------------------------------------------------------------------------
# 4. Boon of Irresistible Offense (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

def irresistible_offense_ability(attacker: Unit) -> str:
    """Return 'strength' or 'dexterity' increased by Boon of Irresistible Offense."""
    lc = getattr(attacker, "level_choices", None) or {}
    stat = str(lc.get("boon_irresistible_ability", "") or "").lower()
    if stat in {"strength", "dexterity"}:
        return stat
    return "strength" if attacker.strength >= attacker.dexterity else "dexterity"


def irresistible_offense_ignores_resistance(attacker: Unit | None, damage_type: str) -> bool:
    """Overcome Defenses (p. 88): B/P/S damage you deal always ignores Resistance."""
    return bool(
        attacker is not None
        and has_feat(attacker, "boon_of_irresistible_offense")
        and damage_type.strip().lower() in {"bludgeoning", "piercing", "slashing"}
    )


def irresistible_offense_nat20_bonus(attacker: Unit | None) -> int:
    """Overwhelming Strike (p. 88): extra damage = increased ability score on nat 20 attack."""
    if attacker is None or not has_feat(attacker, "boon_of_irresistible_offense"):
        return 0
    stat = irresistible_offense_ability(attacker)
    return max(0, int(getattr(attacker, stat, 0)))


# ---------------------------------------------------------------------------
# 5. Boon of Spell Recall — Free Casting (SRD 5.2 p. 88)
# ---------------------------------------------------------------------------

def try_spell_recall(
    caster: Unit,
    rank: int,
    rng: Any,
    *,
    log_fn: Callable[[str], None] | None = None,
) -> tuple[bool, int | None]:
    """Roll 1d4 on Level 1–4 spell casts with Boon of Spell Recall.

    Returns `(recalled, rolled_face)`. Never triggers on Level 5–9 slots,
    cantrips, free casts, scrolls, or non-spell slot conversions.
    """
    if rank not in (1, 2, 3, 4) or not has_feat(caster, "boon_of_spell_recall"):
        return False, None
    roll = Dice(rng).roll(1, 4)
    if roll == rank:
        if log_fn is not None:
            log_fn(
                f"{caster.name}'s Boon of Spell Recall rolls {roll} (matches Level {rank}) "
                "— spell slot is not expended!"
            )
        return True, roll
    return False, roll


def spend_cast_spell_slot(
    caster: Unit,
    rank: int,
    rng: Any,
    *,
    log_fn: Callable[[str], None] | None = None,
) -> bool:
    """Spend one spell slot for casting a spell, honoring Boon of Spell Recall.

    Returns `True` if Boon of Spell Recall preserved the slot (so callers skip
    recording the one-slot-per-turn expenditure in `SpellSlotTurn`).
    """
    from srd.abilities import NO_SLOTS_REASON, SLOT_MISSING_REASONS

    if type(rank) is not int or rank not in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        raise ValueError(f"Unsupported spell slot level: {rank}")
    attr = f"spell_slots_{rank}"
    current = getattr(caster, attr, 0)
    if current <= 0:
        raise ValueError(SLOT_MISSING_REASONS.get(rank, NO_SLOTS_REASON))
    recalled, _roll = try_spell_recall(caster, rank, rng, log_fn=log_fn)
    if not recalled:
        setattr(caster, attr, current - 1)
    return recalled


# ---------------------------------------------------------------------------
# 6. Boon of the Night Spirit — Lighting, Merge with Shadows, Shadowy Form (p. 88)
# ---------------------------------------------------------------------------

def tile_lighting(session: Any, cell: tuple[int, int]) -> Literal["bright", "dim", "dark"]:
    """Authoritative illumination of `cell` independent of Darkvision/Truesight.

    Rules Glossary → Darkness / Dim Light (pp. 180–181) and Boon of the Night
    Spirit (p. 88), rules/SRD_CC_v5.2.pdf.
    """
    from srd.hunter_devotion import light_cells

    # Magical Darkness suppresses ambient/nonmagical light on its tiles.
    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == "darkness":
                if any((t.x, t.y) == cell for t in area.tiles):
                    return "dark"
    # Devotion Paladin L20 Holy Nimbus sheds 30-ft Bright Sunlight.
    for unit in session.units.values():
        if (
            "holy_nimbus" in unit.conditions
            and not incapacitated(unit)
            and max(abs(cell[0] - unit.position.x), abs(cell[1] - unit.position.y)) <= 6
        ):
            return "bright"
    bright, dim = light_cells(session)
    if cell in bright:
        return "bright"
    if cell in dim:
        return "dim"
    if getattr(session, "arena_dark", False):
        return "dark"
    if getattr(session, "arena_dim", False):
        return "dim"
    return "bright"


def unit_in_dim_or_dark(unit: Unit, *, session: Any = None) -> bool:
    """True when `unit` is within Dim Light or Darkness (SRD 5.2 p. 88).

    Evaluates actual environmental/source illumination — Darkvision and
    Truesight do NOT disqualify a creature from standing in Dim Light or Darkness.
    Daylight `Web` (lightly obscured foliage/webbing) does NOT count.
    """
    if "dim_light" in unit.conditions or "darkness" in unit.conditions:
        return True
    cells = list(unit.occupied_cells())
    if not cells:
        return False
    if session is not None:
        return any(tile_lighting(session, cell) in {"dim", "dark"} for cell in cells)
    # Sessionless fallback (isolated unit tests): trust explicit unlit_cells only.
    return bool(unit.unlit_cells and set(cells).issubset(unit.unlit_cells))


def shadowy_form_resists(unit: Unit, damage_type: str, *, session: Any = None) -> bool:
    """Shadowy Form (p. 88): Resistance to all except Psychic and Radiant in Dim/Dark."""
    kind = damage_type.strip().lower()
    if not kind or kind in {"psychic", "radiant"}:
        return False
    return has_feat(unit, "boon_of_the_night_spirit") and unit_in_dim_or_dark(unit, session=session)


def has_merge_with_shadows(unit: Unit) -> bool:
    return "merge_with_shadows" in unit.conditions or any(
        e.get("spell") == "merge_with_shadows" for e in unit.status_sources
    )


def end_merge_with_shadows(
    unit: Unit | None,
    *,
    log_fn: Callable[[str], None] | None = None,
    reason: str = "",
) -> bool:
    """End Merge with Shadows cleanly without stripping unrelated Invisibility sources."""
    if unit is None or not has_merge_with_shadows(unit):
        return False
    from srd.status import remove_status

    had_source = any(e.get("spell") == "merge_with_shadows" for e in unit.status_sources)
    if had_source:
        remove_status(unit, spell="merge_with_shadows")
    if "merge_with_shadows" in unit.conditions:
        unit.conditions = [c for c in unit.conditions if c != "merge_with_shadows"]
        unit.timed_conditions.pop("merge_with_shadows", None)
        if not had_source and not any(
            "invisible" in e.get("conditions", ()) for e in unit.status_sources
        ):
            unit.conditions = [c for c in unit.conditions if c != "invisible"]
            unit.timed_conditions.pop("invisible", None)
    if log_fn is not None:
        suffix = f" ({reason})" if reason else ""
        log_fn(f"{unit.name}'s Merge with Shadows ends{suffix}.")
    return True


# ---------------------------------------------------------------------------
# 7. Boon of Truesight (SRD 5.2 pp. 88, 192)
# ---------------------------------------------------------------------------

def blindsight_range_squares(unit: Unit) -> int:
    """Blindsight range in 5-ft grid squares."""
    senses = set(getattr(unit, "senses", ()))
    best = 0
    if "blindsight" in senses:
        best = max(best, 24)
    from srd.c5_tier4 import has_feral_senses
    if "blindsight_30" in senses or has_feral_senses(unit):
        best = max(best, 6)
    return best


def truesight_range_squares(unit: Unit) -> int:
    """Truesight range in 5-ft grid squares across True Seeing, Boon of Truesight, Witch Sight."""
    senses = set(getattr(unit, "senses", ()))
    best = 0
    if "truesight" in senses or "truesight_120" in senses:
        best = max(best, 24)  # 120 ft (True Seeing / monster Truesight)
    if "truesight_60" in senses or has_feat(unit, "boon_of_truesight"):
        best = max(best, 12)  # 60 ft (Boon of Truesight, p. 88)
    if "truesight_30" in senses:
        best = max(best, 6)   # 30 ft (Witch Sight, p. 72)
    from srd.c5_warlock import has_invocation
    if has_invocation(unit, "witch_sight"):
        best = max(best, 6)
    return best


def has_truesight_to(observer: Unit, target_or_cell: Unit | tuple[int, int]) -> bool:
    """True when `observer` sees `target_or_cell` within active Truesight range."""
    if "blinded" in observer.conditions or "unconscious" in observer.conditions:
        return False
    ts_range = truesight_range_squares(observer)
    if ts_range <= 0:
        return False
    if isinstance(target_or_cell, tuple):
        tx, ty = target_or_cell
        dist = min(
            max(abs(ox - tx), abs(oy - ty))
            for ox, oy in observer.occupied_cells()
        )
    else:
        dist = footprint_distance(observer, target_or_cell)
    return dist <= ts_range


def is_visual_illusion_spell(spell_id: str | None) -> bool:
    return bool(spell_id and spell_id.lower() in VISUAL_ILLUSION_SPELLS)
