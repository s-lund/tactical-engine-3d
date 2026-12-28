"""SRD 5.2 creatures and X1 reviewed adaptations for Blackmarsh — Atacyl's Legacy (L5–8).

Canonical rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``):
- Monsters → Wraith (pp. 339–340) — exact unmodified SRD 5.2 stat block.
- Monsters → Mages → Mage (p. 302) — exact unmodified SRD 5.2 stat block.
- Monsters → Skeleton (p. 322), Zombie (p. 340), Specter (p. 324), Wight (p. 338),
  Cultist & Cultist Fanatic (p. 275) — reused verbatim from ``srd/monsters.py`` and
  ``srd/monsters_v5.py`` without modifying historical frozen registries.
- X1 reviewed adaptations (approved in ``docs/adventures/blackmarsh/legacy/GRILL_DECISIONS.md``):
  - Sir Autse Darkheart (``darkheart_wraith``, CR 8, 3,900 XP): legacy ``Ftr12`` Wraith
    commander (Blackmarsh 0918, RTF L274–275) adapted strictly on the SRD 5.2 Wraith
    chassis (pp. 339–340) with documented martial commander traits grounded in Gladiator
    (p. 286), Knight (p. 299), and Warrior Veteran (p. 334).
  - Aging Coven Warlock (``coven_warlock``, CR 4, 1,100 XP): surviving elder of Atacyl's
    Coven (Blackmarsh 1214, RTF L294–295) adapted from Cultist Fanatic (p. 275), Mage
    (p. 302), and SRD 5.2 Warlock class features/spells (pp. 73–75, 117–142).

Spell & rule interactions modeled here (ready for sequential integration):
- Playing the Game → Hit Point Maximum of 0 (p. 17)
- Spells → Aura of Life (p. 111), Daylight (p. 122), Death Ward (p. 122),
  Greater Restoration (p. 137), Revivify (p. 159), Sunbeam (pp. 166–167)
- Classes → Cleric → Turn Undead / Sear Undead (p. 37)

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from srd.monsters import (
    BY_ID as V2_BY_ID,
    CULTIST,
    CULTIST_FANATIC,
    SKELETON,
    ZOMBIE,
    Attack,
    Rider,
    Spellcasting,
    StatBlock,
    apply_block,
)
from srd.monsters_v5 import SPECTER, V5_BY_ID, WIGHT, DrainBlock, apply_v5_block


@dataclass(frozen=True)
class CreateSpecterAction:
    """Monsters → Wraith → Create Specter (p. 340, rules/SRD_CC_v5.2.pdf)."""

    range_feet: int = 10
    max_corpse_age_rounds: int = 10  # 1 minute = 10 combat rounds
    max_controlled: int = 7
    required_creature_type: str = "humanoid"
    spawn_block_id: str = "specter"


@dataclass(frozen=True)
class ParryReaction:
    """Martial Parry reaction grounded in Gladiator (p. 286) / Knight (p. 299) / Warrior Veteran (p. 334)."""

    ac_bonus: int
    requires_weapon: bool = True


@dataclass(frozen=True)
class CommanderOrderAction:
    """X1 Bonus Action representing Sir Autse Darkheart's tactical martial command (Q2 Grill lock)."""

    name: str = "Commander's Order"
    range_feet: int = 30
    target_creature_type: str = "undead"
    uses_per_turn: int = 1
    effects: tuple[str, ...] = ("move_half_speed", "reaction_weapon_attack")


@dataclass(frozen=True)
class ReactionSpell:
    """Printed monster reaction spellcasting (e.g., Mage Protective Magic p. 302)."""

    name: str
    spells: tuple[str, ...]
    uses_per_day: int


@dataclass(frozen=True)
class LegacyBlock(DrainBlock):
    """Exact SRD 5.2 or X1-documented creature block for Blackmarsh — Atacyl's Legacy."""

    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""
    create_specter: CreateSpecterAction | None = None
    parry: ParryReaction | None = None
    commander_order: CommanderOrderAction | None = None
    reaction_spell: ReactionSpell | None = None
    multiattack_options: tuple[tuple[str, ...], ...] = ()
    max_drain_per_turn: int = 1
    languages: tuple[str, ...] = ("common",)


# ---------------------------------------------------------------------------
# Exact unmodified SRD 5.2 stat blocks
# ---------------------------------------------------------------------------

WRAITH = LegacyBlock(
    id="wraith",
    srd_ref="Wraith",
    page=339,  # Spans pp. 339–340 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="undead",
    armor_class=13,
    hp=67,
    hit_dice="9d8 + 27",
    speed_feet=5,
    scores=(6, 16, 16, 12, 14, 15),
    saves=dict(STR=-2, DEX=3, CON=3, INT=1, WIS=2, CHA=2),
    initiative=3,
    damage_resistances=("acid", "bludgeoning", "cold", "fire", "piercing", "slashing"),
    damage_immunities=("necrotic", "poison"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
        "unconscious",
    ),
    darkvision_feet=60,
    passive_perception=12,
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    fly_feet=60,
    hover=True,
    attacks=(
        Attack("life_drain", "Life Drain", "melee", 6, 4, 8, 3, "necrotic", reach_feet=5),
    ),
    drain_attacks=("life_drain",),
    traits=("incorporeal_movement", "sunlight_sensitivity"),
    create_specter=CreateSpecterAction(),
    multiattack_options=(("life_drain",),),
    max_drain_per_turn=1,
    languages=("common", "elvish", "draconic"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0918 (RTF L274–275)",
)

MAGE = LegacyBlock(
    id="mage",
    srd_ref="Mage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=81,
    hit_dice="18d8",
    speed_feet=30,
    scores=(9, 14, 11, 17, 12, 11),
    saves=dict(STR=-1, DEX=2, CON=0, INT=6, WIS=4, CHA=0),
    initiative=2,
    skills=dict(arcana=6, history=6, perception=4),
    gear=("wand",),
    passive_perception=14,
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    attacks=(
        Attack(
            "arcane_burst",
            "Arcane Burst",
            "ranged_weapon",
            6,
            3,
            8,
            3,
            "force",
            reach_feet=5,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("arcane_burst", "arcane_burst", "arcane_burst"),
    multiattack_options=(("arcane_burst", "arcane_burst", "arcane_burst"),),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=14,
        attack_bonus=6,
        at_will=("detect_magic", "light", "mage_armor", "mage_hand", "prestidigitation"),
        per_day={"fireball": 2, "invisibility": 2, "cone_of_cold": 1, "fly": 1},
        bonus_per_day={"misty_step": 3},
    ),
    reaction_spell=ReactionSpell("Protective Magic", ("counterspell", "shield"), 3),
    max_drain_per_turn=0,
    languages=("common", "elvish", "draconic", "abyssal"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1214 (RTF L294–295)",
)


# ---------------------------------------------------------------------------
# X1 Reviewed SRD 5.2 Adaptations (documented in GRILL_DECISIONS.md)
# ---------------------------------------------------------------------------

DARKHEART_WRAITH = LegacyBlock(
    id="darkheart_wraith",
    srd_ref="Wraith",
    page=339,
    size="medium",
    creature_type="undead",
    armor_class=16,
    hp=127,
    hit_dice="15d8 + 60",
    speed_feet=5,
    scores=(18, 16, 18, 13, 14, 16),
    # PB +3; Fighter STR/CON save proficiencies + commander WIS discipline
    saves=dict(STR=7, DEX=3, CON=7, INT=1, WIS=5, CHA=3),
    initiative=3,
    skills=dict(athletics=7, intimidation=6, perception=5),
    damage_resistances=("acid", "bludgeoning", "cold", "fire", "piercing", "slashing"),
    damage_immunities=("necrotic", "poison"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
        "unconscious",
    ),
    darkvision_feet=60,
    passive_perception=15,
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    fly_feet=60,
    hover=True,
    attacks=(
        Attack(
            "spectral_greatsword",
            "Spectral Greatsword",
            "melee",
            7,
            2,
            6,
            4,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 8, 0, "necrotic"),
        ),
        Attack(
            "life_drain",
            "Life Drain",
            "melee",
            7,
            4,
            8,
            3,
            "necrotic",
            reach_feet=5,
        ),
    ),
    # Default multiattack: one Spectral Greatsword + one Life Drain (explicitly capped at 1 Drain/turn).
    multiattack=("spectral_greatsword", "life_drain"),
    multiattack_options=(
        ("spectral_greatsword", "spectral_greatsword"),
        ("spectral_greatsword", "life_drain"),
    ),
    drain_attacks=("life_drain",),
    max_drain_per_turn=1,
    traits=("incorporeal_movement", "sunlight_sensitivity", "martial_commander"),
    create_specter=CreateSpecterAction(),
    parry=ParryReaction(ac_bonus=3, requires_weapon=True),
    commander_order=CommanderOrderAction(),
    languages=("common", "elvish", "draconic"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 Q2-approved CR 8 Wraith Martial Commander representing legacy Ftr12 Sir Autse "
        "Darkheart on exact SRD 5.2 Wraith chassis (pp. 339–340) with martial traits grounded "
        "in Gladiator (p. 286, Parry +3), Knight (p. 299, Frightened immunity), and Warrior "
        "Veteran (p. 334, Multiattack Greatsword); Life Drain explicitly capped at 1/turn."
    ),
    source_anchor="blackmarsh.hex.0918 (RTF L274–275)",
)

COVEN_WARLOCK = LegacyBlock(
    id="coven_warlock",
    srd_ref="Cultist Fanatic",
    page=275,
    size="medium",
    creature_type="humanoid",
    armor_class=14,
    hp=65,
    hit_dice="10d8 + 20",
    speed_feet=30,
    scores=(8, 14, 14, 14, 13, 17),
    # PB +2; Warlock WIS/CHA save proficiencies (SRD p. 73)
    saves=dict(STR=-1, DEX=2, CON=2, INT=2, WIS=3, CHA=5),
    initiative=2,
    skills=dict(arcana=4, deception=5, history=4, perception=3),
    # Fiend Patron Fiendish Resilience (SRD p. 75) tuned to Necrotic from a century of marsh wards
    damage_resistances=("necrotic",),
    gear=("arcane_focus_staff",),
    darkvision_feet=60,
    passive_perception=13,
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "eldritch_blast",
            "Eldritch Blast",
            "ranged_weapon",
            5,
            1,
            10,
            3,
            "force",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
        Attack(
            "ritual_staff",
            "Ritual Staff",
            "melee",
            1,
            1,
            6,
            -1,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 6, 0, "necrotic"),
        ),
    ),
    multiattack=("eldritch_blast", "eldritch_blast"),
    multiattack_options=(
        ("eldritch_blast", "eldritch_blast"),
        ("ritual_staff",),
    ),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=13,
        attack_bonus=5,
        at_will=("eldritch_blast", "detect_magic", "mage_armor", "minor_illusion"),
        per_day={"hold_person": 2, "dispel_magic": 1, "counterspell": 1, "dimension_door": 1},
        bonus_per_day={"hex": 2},
    ),
    reaction_spell=ReactionSpell("Hellish Rebuke", ("hellish_rebuke",), 1),
    max_drain_per_turn=0,
    traits=("aging_coven_elder",),
    languages=("common", "elvish", "abyssal"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 Q1-approved CR 4 Aging Coven Warlock representing surviving elders of Atacyl's "
        "Coven (1214, RTF L294–295) adapted from Cultist Fanatic (p. 275), Mage (p. 302), "
        "and SRD 5.2 Warlock class features/spells (pp. 73–75, 117–142). Primary role is "
        "non-hostile parley/countermeasure aid; combat profile is fragile elder caster."
    ),
    source_anchor="blackmarsh.hex.1214 (RTF L294–295)",
)


# ---------------------------------------------------------------------------
# Registries & Unit Overlay
# ---------------------------------------------------------------------------

LEGACY_EXACT_BLOCKS: dict[str, LegacyBlock] = {
    "Wraith": WRAITH,
    "Mage": MAGE,
}

LEGACY_ADAPTED_BLOCKS: dict[str, LegacyBlock] = {
    "darkheart_wraith": DARKHEART_WRAITH,
    "coven_warlock": COVEN_WARLOCK,
}

LEGACY_BY_ID: dict[str, StatBlock] = {
    "wraith": WRAITH,
    "mage": MAGE,
    "darkheart_wraith": DARKHEART_WRAITH,
    "coven_warlock": COVEN_WARLOCK,
    # Reused exact SRD 5.2 blocks from frozen registries (read-only references)
    "skeleton": SKELETON,
    "zombie": ZOMBIE,
    "specter": SPECTER,
    "wight": WIGHT,
    "cultist": CULTIST,
    "cultist_fanatic": CULTIST_FANATIC,
}

LEGACY_KINDS: dict[str, str] = {
    "wraith": "wraith",
    "darkheart_wraith": "darkheart_wraith",
    "coven_warlock": "coven_warlock",
    "mage": "coven_warlock",
    "skeleton": "skeleton",
    "zombie": "zombie",
    "specter": "specter",
    "wight": "wight",
    "cultist": "cultist",
    "cultist_fanatic": "cultist_fanatic",
}


def resolve_legacy_creature(block_id_or_ref: str) -> StatBlock:
    """Resolve an exact legacy creature ID or exact SRD ref; fail loudly otherwise."""
    if block_id_or_ref in LEGACY_BY_ID:
        return LEGACY_BY_ID[block_id_or_ref]
    if block_id_or_ref in LEGACY_EXACT_BLOCKS:
        return LEGACY_EXACT_BLOCKS[block_id_or_ref]
    for block in (SKELETON, ZOMBIE, SPECTER, WIGHT, CULTIST, CULTIST_FANATIC):
        if block.srd_ref == block_id_or_ref:
            return block
    raise ValueError(f"Unknown Atacyl's Legacy creature reference: {block_id_or_ref}")


def legacy_block_for(unit: Any) -> StatBlock | None:
    """Look up the stat block for a unit across legacy, v5, and v2 registries."""
    key = getattr(unit, "stat_block", "") or ""
    return LEGACY_BY_ID.get(key) or V5_BY_ID.get(key) or V2_BY_ID.get(key)


LEGACY_BLOCKS: dict[str, StatBlock] = {
    **LEGACY_EXACT_BLOCKS,
    "Sir Autse Darkheart": DARKHEART_WRAITH,
    "Coven Warlock": COVEN_WARLOCK,
}

# Synced UnitKind values for Atacyl's Legacy (Slice 1) combatants.
LEGACY_STANDIN_KINDS: dict[str, str] = {
    "Wraith": "wraith",
    "Sir Autse Darkheart": "darkheart_wraith",
    "Coven Warlock": "coven_warlock",
    "Mage": "mage",
}


def block_for_any(unit: Any) -> StatBlock | None:
    """Unified stat-block lookup across Legacy, Borders, Raven, Botanical (v6), Lower Works (v5), and v2."""
    key = getattr(unit, "stat_block", "")
    if not key:
        return None
    found = LEGACY_BY_ID.get(key)
    if found is not None:
        return found
    from srd.creatures_borders import BORDERS_BY_ID

    borders = BORDERS_BY_ID.get(key)
    if borders is not None:
        return borders
    from srd.creatures_raven import RAVEN_BY_ID

    raven = RAVEN_BY_ID.get(key)
    if raven is not None:
        return raven
    from srd.creatures_vasan import VASAN_BY_ID

    vasan = VASAN_BY_ID.get(key)
    if vasan is not None:
        return vasan
    from srd.creatures_smoking_bay import SMOKING_BAY_BY_ID

    smoking_bay = SMOKING_BAY_BY_ID.get(key)
    if smoking_bay is not None:
        return smoking_bay
    from srd.creatures_ostrobard import OSTROBARD_BY_ID

    ostrobard = OSTROBARD_BY_ID.get(key)
    if ostrobard is not None:
        return ostrobard
    from srd.creatures_dragon_mountain import DRAGON_MOUNTAIN_BY_ID

    dragon_mountain = DRAGON_MOUNTAIN_BY_ID.get(key)
    if dragon_mountain is not None:
        return dragon_mountain
    from srd.creatures_western_wilds import WESTERN_WILDS_BY_ID

    western_wilds = WESTERN_WILDS_BY_ID.get(key)
    if western_wilds is not None:
        return western_wilds
    from srd.creatures_southern_frontier import SOUTHERN_FRONTIER_BY_ID

    southern_frontier = SOUTHERN_FRONTIER_BY_ID.get(key)
    if southern_frontier is not None:
        return southern_frontier
    from srd.creatures_greywoods_shire import GREYWOODS_SHIRE_BY_ID

    greywoods_shire = GREYWOODS_SHIRE_BY_ID.get(key)
    if greywoods_shire is not None:
        return greywoods_shire
    from srd.creatures_northeast_wilds import NORTHEAST_WILDS_BY_ID, ORC_RAVINE_WARCHIEF

    if key == "orc_ravine_warchief":
        return ORC_RAVINE_WARCHIEF
    northeast_wilds = NORTHEAST_WILDS_BY_ID.get(key)
    if northeast_wilds is not None:
        return northeast_wilds
    from srd.creatures_castle_intrigue import CASTLE_INTRIGUE_BY_ID

    castle_intrigue = CASTLE_INTRIGUE_BY_ID.get(key)
    if castle_intrigue is not None:
        return castle_intrigue
    from srd.monsters_v6 import block_for as v6_block_for

    return v6_block_for(unit)


def apply_legacy_block(unit: Any, block: StatBlock) -> Any:
    """Overlay a LegacyBlock (or reused DrainBlock/StatBlock) onto a Unit cleanly."""
    if isinstance(block, DrainBlock):
        apply_v5_block(unit, block)
    else:
        apply_block(unit, block)
    if isinstance(block, LegacyBlock):
        if block.reaction_spell is not None:
            unit.feature_uses[f"reaction:{block.reaction_spell.name.lower().replace(' ', '_')}"] = (
                block.reaction_spell.uses_per_day
            )
        if block.create_specter is not None:
            unit.feature_uses["controlled_specters"] = 0
        if block.parry is not None:
            unit.feature_uses["parry_ac_bonus"] = block.parry.ac_bonus
        if hasattr(unit, "languages"):
            unit.languages = list(block.languages)
    return unit


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Mechanical Resolvers (standalone; wired at Integration Gate)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SunlightZone:
    """Active sunlight source (SRD 5.2 Daylight p. 122: 60 ft Sphere; Sunbeam p. 166: 30 ft)."""

    center: tuple[int, int]
    radius_feet: int
    source_spell: str  # 'daylight', 'sunbeam', or 'exterior_daylight'


def chebyshev_feet(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 5


def has_sunlight_sensitivity(block: StatBlock | None) -> bool:
    return block is not None and "sunlight_sensitivity" in block.traits


def is_incorporeal(block: StatBlock | None) -> bool:
    return block is not None and "incorporeal_movement" in block.traits


def is_in_sunlight(
    pos: tuple[int, int],
    zones: tuple[SunlightZone, ...] = (),
    *,
    exterior_daylight: bool = False,
) -> bool:
    """True when `pos` is in open exterior daylight or inside any active sunlight zone."""
    if exterior_daylight:
        return True
    return any(chebyshev_feet(pos, z.center) <= z.radius_feet for z in zones)


def extract_sunlight_zones_from_units(units: Any) -> tuple[SunlightZone, ...]:
    """Extract live SunlightZones from GameSession Units (Daylight AreaEffects & Sunbeam motes).

    Verified directly against live ``game_c5_l3.py:_resolve_daylight`` (AreaEffect ``daylight``,
    60-ft radius, SRD 5.2 p. 122) and ``game_c5_l4_l6.py:_resolve_sunbeam`` (condition ``sunbeam``
    + ``spell_modifiers["sunbeam"]["sunlight_radius_feet"] == 30``, SRD 5.2 pp. 166–167).
    """
    zones: list[SunlightZone] = []
    for unit in units:
        for area in getattr(unit, "area_effects", ()):
            if getattr(area, "ability_id", None) == "daylight":
                origin = area.origin
                zones.append(
                    SunlightZone(
                        center=(int(origin.x), int(origin.y)),
                        radius_feet=60,
                        source_spell="daylight",
                    )
                )
        conditions = getattr(unit, "conditions", ())
        if "sunbeam" in conditions and not getattr(unit, "dead", False):
            meta = (getattr(unit, "spell_modifiers", {}) or {}).get("sunbeam") or {}
            radius = int(meta.get("sunlight_radius_feet", 30))
            pos = unit.position
            zones.append(
                SunlightZone(
                    center=(int(pos.x), int(pos.y)),
                    radius_feet=radius,
                    source_spell="sunbeam",
                )
            )
    return tuple(zones)


def sunlight_sensitivity_disadvantage(
    block: StatBlock | None,
    pos: tuple[int, int],
    zones: tuple[SunlightZone, ...] = (),
    *,
    exterior_daylight: bool = False,
) -> bool:
    """SRD 5.2 pp. 324, 338, 340: While in sunlight, Disadvantage on ability checks & attack rolls."""
    return has_sunlight_sensitivity(block) and is_in_sunlight(
        pos, zones, exterior_daylight=exterior_daylight
    )


def incorporeal_object_damage(block: StatBlock | None, *, ended_inside_object: bool, dice: Any) -> int:
    """SRD 5.2 pp. 324, 340: 5 (1d10) Force damage if ending turn inside an object."""
    if not ended_inside_object or not is_incorporeal(block):
        return 0
    return int(dice.roll(1, 10))


@dataclass(frozen=True)
class LifeDrainOutcome:
    """Exact result of Wraith/Specter/Wight Life Drain against a target."""

    raw_necrotic: int
    damage_taken: int
    hp_after: int
    hp_max_after: int
    hp_max_reduction_delta: int
    hp_max_reduction_total: int
    aura_of_life_blocked_drain: bool
    death_ward_triggered: bool
    dead_from_hp_max_zero: bool
    dropped_to_zero_hp: bool


def resolve_life_drain(
    *,
    hp: int,
    hp_max: int,
    hp_max_reduction: int,
    raw_necrotic: int,
    necrotic_resistant: bool = False,
    necrotic_immune: bool = False,
    aura_of_life_active: bool = False,
    death_ward_active: bool = False,
    temp_hp: int = 0,
) -> LifeDrainOutcome:
    """Resolve SRD 5.2 Life Drain with exact Aura of Life (p. 111), Death Ward (p. 122),
    and Hit Point Maximum of 0 (p. 17) rules.

    - Aura of Life grants Necrotic Resistance AND prevents Hit Point maximum reduction.
    - Otherwise, Hit Point maximum decreases by the damage taken (including damage absorbed
      by Temporary Hit Points, matching BM20 ``srd/drain.py`` policy).
    - If Hit Point maximum reaches 0, the target dies (p. 17). Death Ward's first clause
      prevents dropping to 0 HP while ``hp_max > 0``; its second clause negates instant-death
      effects *without dealing damage* (p. 122), so it does not prevent death from ``hp_max == 0``
      caused by damaging Life Drain.
    """
    raw = max(0, int(raw_necrotic))
    if necrotic_immune or raw == 0:
        return LifeDrainOutcome(
            raw_necrotic=raw,
            damage_taken=0,
            hp_after=hp,
            hp_max_after=hp_max,
            hp_max_reduction_delta=0,
            hp_max_reduction_total=hp_max_reduction,
            aura_of_life_blocked_drain=False,
            death_ward_triggered=False,
            dead_from_hp_max_zero=False,
            dropped_to_zero_hp=False,
        )

    effective_res = necrotic_resistant or aura_of_life_active
    damage_taken = raw // 2 if effective_res else raw

    # Absorb with temp HP first for current HP tracking; BM20 rule keeps reduction = damage_taken.
    remaining_dmg = max(0, damage_taken - max(0, temp_hp))
    new_hp = max(0, hp - remaining_dmg)

    if aura_of_life_active:
        reduction_delta = 0
        new_hp_max = hp_max
        new_reduction_total = hp_max_reduction
        aura_blocked = damage_taken > 0
    else:
        reduction_delta = min(damage_taken, max(0, hp_max))
        new_hp_max = max(0, hp_max - reduction_delta)
        new_reduction_total = hp_max_reduction + reduction_delta
        aura_blocked = False

    new_hp = min(new_hp, new_hp_max)
    dead_from_max_zero = new_hp_max <= 0

    death_ward_triggered = False
    if not dead_from_max_zero and new_hp <= 0 and death_ward_active:
        # SRD 5.2 Death Ward (p. 122): drops to 1 HP instead of 0 HP once, and spell ends.
        new_hp = 1
        death_ward_triggered = True

    return LifeDrainOutcome(
        raw_necrotic=raw,
        damage_taken=damage_taken,
        hp_after=new_hp,
        hp_max_after=new_hp_max,
        hp_max_reduction_delta=reduction_delta,
        hp_max_reduction_total=new_reduction_total,
        aura_of_life_blocked_drain=aura_blocked,
        death_ward_triggered=death_ward_triggered,
        dead_from_hp_max_zero=dead_from_max_zero,
        dropped_to_zero_hp=(new_hp <= 0 and not dead_from_max_zero),
    )


@dataclass(frozen=True)
class CreateSpecterCheck:
    allowed: bool
    reason: str = ""


def check_create_specter(
    block: LegacyBlock | StatBlock | None,
    *,
    wraith_pos: tuple[int, int],
    corpse_pos: tuple[int, int],
    corpse_dead: bool,
    corpse_creature_type: str,
    rounds_since_death: int,
    controlled_specters: int,
    action_available: bool = True,
    corpse_already_raised: bool = False,
) -> CreateSpecterCheck:
    """Validate SRD 5.2 Wraith Create Specter (p. 340, rules/SRD_CC_v5.2.pdf)."""
    spec = getattr(block, "create_specter", None)
    if spec is None:
        return CreateSpecterCheck(False, "creature_lacks_create_specter")
    if not action_available:
        return CreateSpecterCheck(False, "requires_action")
    if not corpse_dead:
        return CreateSpecterCheck(False, "target_not_dead")
    if corpse_already_raised:
        return CreateSpecterCheck(False, "corpse_already_raised")
    if corpse_creature_type != spec.required_creature_type:
        return CreateSpecterCheck(False, "target_must_be_humanoid")
    if chebyshev_feet(wraith_pos, corpse_pos) > spec.range_feet:
        return CreateSpecterCheck(False, "corpse_out_of_10ft_range")
    if rounds_since_death < 0 or rounds_since_death > spec.max_corpse_age_rounds:
        return CreateSpecterCheck(False, "corpse_dead_longer_than_1_minute")
    if controlled_specters >= spec.max_controlled:
        return CreateSpecterCheck(False, "max_7_specters_controlled")
    return CreateSpecterCheck(True, "ok")


@dataclass(frozen=True)
class ParryResult:
    triggered: bool
    effective_ac: int
    turned_into_miss: bool


def resolve_parry(
    block: LegacyBlock | StatBlock | None,
    *,
    attack_total: int,
    base_ac: int,
    is_melee_attack: bool = True,
    is_critical: bool = False,
    reaction_available: bool = True,
    holding_weapon: bool = True,
) -> ParryResult:
    """Resolve Parry reaction (+3 AC for Darkheart; never stops a natural-20 critical hit)."""
    parry = getattr(block, "parry", None)
    if (
        parry is None
        or not is_melee_attack
        or not reaction_available
        or (parry.requires_weapon and not holding_weapon)
        or is_critical
    ):
        return ParryResult(False, base_ac, False)
    if attack_total < base_ac:
        return ParryResult(False, base_ac, False)
    boosted_ac = base_ac + parry.ac_bonus
    if attack_total < boosted_ac:
        return ParryResult(True, boosted_ac, True)
    return ParryResult(False, base_ac, False)


@dataclass(frozen=True)
class CommanderOrderCheck:
    allowed: bool
    reason: str = ""


def check_commanders_order(
    block: LegacyBlock | StatBlock | None,
    *,
    commander_pos: tuple[int, int],
    ally_pos: tuple[int, int],
    ally_creature_type: str,
    ally_alive: bool,
    ally_incapacitated: bool = False,
    ally_reaction_available: bool = True,
    bonus_available: bool = True,
    effect: str = "reaction_weapon_attack",
) -> CommanderOrderCheck:
    """Validate Darkheart's X1 Commander's Order Bonus Action."""
    order = getattr(block, "commander_order", None)
    if order is None:
        return CommanderOrderCheck(False, "creature_lacks_commanders_order")
    if not bonus_available:
        return CommanderOrderCheck(False, "requires_bonus_action")
    if effect not in order.effects:
        return CommanderOrderCheck(False, "unsupported_order_effect")
    if not ally_alive or ally_incapacitated:
        return CommanderOrderCheck(False, "ally_cannot_act")
    if ally_creature_type != order.target_creature_type:
        return CommanderOrderCheck(False, "ally_must_be_undead")
    if chebyshev_feet(commander_pos, ally_pos) > order.range_feet:
        return CommanderOrderCheck(False, "ally_out_of_30ft_range")
    if effect == "reaction_weapon_attack" and not ally_reaction_available:
        return CommanderOrderCheck(False, "ally_lacks_reaction")
    return CommanderOrderCheck(True, "ok")


def validate_multiattack_choice(block: LegacyBlock, chosen_attacks: tuple[str, ...]) -> bool:
    """Verify a multiattack tuple is legal and never exceeds `max_drain_per_turn`."""
    if chosen_attacks not in block.multiattack_options:
        return False
    drain_count = sum(1 for atk_id in chosen_attacks if atk_id in block.drain_attacks)
    return drain_count <= block.max_drain_per_turn
