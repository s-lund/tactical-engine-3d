"""SRD 5.2 Warlock, Eldritch Invocations, Fiend Patron & 6 new spells (Levels 1–12).

Canonical source: Classes → Warlock (pp. 70–76), Spell Descriptions:
Eldritch Blast (p. 127), Hellish Rebuke (p. 140), Hex (p. 140),
Phantasmal Force (pp. 151–152), Contact Other Plane (p. 119), Geas (p. 135),
rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE.

All durable Warlock build state lives in `Unit.level_choices`, `Unit.feature_uses`,
and `Unit.spell_modifiers["c5_warlock"]` so `Unit.model_fields` remains closed.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import ceil
from typing import Any

from models import Unit
from srd.classes import kit_of_kind
from srd.dice import ability_modifier
from srd.feature_rules import is_subclass

WARLOCK_META_KEY = "c5_warlock"

WARLOCK_NEW_SPELL_IDS: frozenset[str] = frozenset({
    "eldritch_blast",
    "hex",
    "hellish_rebuke",
    "phantasmal_force",
    "contact_other_plane",
    "geas",
})

WARLOCK_FEATURE_IDS: frozenset[str] = frozenset({
    "magical_cunning",
    "pact_of_the_blade",
    "fiendish_resilience",
    "transfer_hex",
    "contact_patron",
})

WARLOCK_ALL_ACTIVE_IDS: frozenset[str] = WARLOCK_NEW_SPELL_IDS | WARLOCK_FEATURE_IDS

WARLOCK_ICON_IDS: tuple[str, ...] = (
    "eldritch_blast",
    "hex",
    "hellish_rebuke",
    "phantasmal_force",
    "contact_other_plane",
    "geas",
    "magical_cunning",
    "pact_of_the_blade",
    "eldritch_smite",
    "dark_ones_own_luck",
    "fiendish_resilience",
)

# Warlock Features table, rules/SRD_CC_v5.2.pdf p. 71:
# level -> (invocations, cantrips, prepared, pact_slots, pact_slot_level)
WARLOCK_TABLE: dict[int, tuple[int, int, int, int, int]] = {
    1:  (1, 2, 2,  1, 1),
    2:  (3, 2, 3,  2, 1),
    3:  (3, 2, 4,  2, 2),
    4:  (3, 3, 5,  2, 2),
    5:  (5, 3, 6,  2, 3),
    6:  (5, 3, 7,  2, 3),
    7:  (6, 3, 8,  2, 4),
    8:  (6, 3, 9,  2, 4),
    9:  (7, 3, 10, 2, 5),
    10: (7, 4, 10, 2, 5),
    11: (7, 4, 11, 3, 5),
    12: (8, 4, 11, 3, 5),
    13: (8, 4, 12, 3, 5),
    14: (8, 4, 12, 3, 5),
    15: (9, 4, 13, 3, 5),
    16: (9, 4, 13, 3, 5),
    17: (9, 4, 14, 4, 5),
    18: (10, 4, 14, 4, 5),
    19: (10, 4, 15, 4, 5),
    20: (10, 4, 15, 4, 5),
}

# Fiend Patron always-prepared spells (p. 76).
FIEND_SPELLS_L3: tuple[str, ...] = ("burning_hands", "command", "scorching_ray", "suggestion")
FIEND_SPELLS_L5: tuple[str, ...] = ("fireball", "stinking_cloud")
FIEND_SPELLS_L7: tuple[str, ...] = ("fire_shield", "wall_of_fire")
FIEND_SPELLS_L9: tuple[str, ...] = ("geas", "insect_plague")

# Eligible L6–L9 Warlock Mystic Arcanum spells in catalog (SRD 5.2 pp. 75–76).
MYSTIC_ARCANUM_L6_POOL: tuple[str, ...] = ("circle_of_death", "create_undead", "eyebite", "true_seeing")
MYSTIC_ARCANUM_L7_POOL: tuple[str, ...] = ("etherealness", "finger_of_death", "forcecage")
MYSTIC_ARCANUM_L8_POOL: tuple[str, ...] = ("befuddlement", "dominate_monster", "glibness", "power_word_stun")
MYSTIC_ARCANUM_L9_POOL: tuple[str, ...] = ("foresight", "power_word_kill", "weird")
MYSTIC_ARCANUM_POOLS: dict[int, tuple[str, ...]] = {
    6: MYSTIC_ARCANUM_L6_POOL,
    7: MYSTIC_ARCANUM_L7_POOL,
    8: MYSTIC_ARCANUM_L8_POOL,
    9: MYSTIC_ARCANUM_L9_POOL,
}
MYSTIC_ARCANUM_UNLOCK_LEVEL: dict[int, int] = {6: 11, 7: 13, 8: 15, 9: 17}

FIENDISH_RESILIENCE_TYPES: tuple[str, ...] = (
    "acid",
    "bludgeoning",
    "cold",
    "fire",
    "lightning",
    "necrotic",
    "piercing",
    "poison",
    "psychic",
    "radiant",
    "slashing",
    "thunder",
)

PACT_BLADE_DAMAGE_TYPES: tuple[str, ...] = ("normal", "necrotic", "psychic", "radiant")

# Complete Warlock L0–L6 spell list membership from rules/SRD_CC_v5.2.pdf p. 75.
WARLOCK_CLASS_SPELLS: frozenset[str] = frozenset({
    # L0 Cantrips
    "chill_touch", "eldritch_blast", "mage_hand", "minor_illusion",
    "poison_spray", "prestidigitation", "true_strike",
    # L1
    "bane", "charm_person", "comprehend_languages", "detect_magic",
    "expeditious_retreat", "hellish_rebuke", "hex", "hideous_laughter",
    "illusory_script", "protection_from_evil_and_good", "speak_with_animals", "unseen_servant",
    # L2
    "darkness", "enthrall", "hold_person", "invisibility", "mind_spike",
    "mirror_image", "misty_step", "ray_of_enfeeblement", "spider_climb", "suggestion",
    # L3
    "counterspell", "dispel_magic", "fear", "fly", "gaseous_form",
    "hypnotic_pattern", "magic_circle", "major_image", "remove_curse", "tongues", "vampiric_touch",
    # L4
    "banishment", "blight", "charm_monster", "dimension_door",
    # L5
    "contact_other_plane", "hold_monster",
    # L6
    "circle_of_death", "create_undead", "eyebite", "true_seeing",
    # L7
    "etherealness", "finger_of_death", "forcecage",
    # L8
    "befuddlement", "dominate_monster", "glibness", "power_word_stun",
    # L9
    "foresight", "power_word_kill", "weird",
})

# Exact spell metadata for the 6 newly added SRD 5.2 spells (for spell_lists.json sync).
NEW_SPELL_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "eldritch_blast": {
        "name": "Eldritch Blast",
        "level": 0,
        "school": "evocation",
        "classes": ["warlock"],
    },
    "hellish_rebuke": {
        "name": "Hellish Rebuke",
        "level": 1,
        "school": "evocation",
        "classes": ["warlock"],
    },
    "hex": {
        "name": "Hex",
        "level": 1,
        "school": "enchantment",
        "classes": ["warlock"],
    },
    "phantasmal_force": {
        "name": "Phantasmal Force",
        "level": 2,
        "school": "illusion",
        "classes": ["bard", "sorcerer", "wizard"],
    },
    "contact_other_plane": {
        "name": "Contact Other Plane",
        "level": 5,
        "school": "divination",
        "classes": ["warlock", "wizard"],
    },
    "geas": {
        "name": "Geas",
        "level": 5,
        "school": "enchantment",
        "classes": ["bard", "cleric", "druid", "paladin", "wizard"],
    },
}


@dataclass(frozen=True, slots=True)
class InvocationDef:
    id: str
    label: str
    min_level: int = 1
    requires_invocation: str = ""
    at_will_spell: str = ""
    description: str = ""


# Eldritch Invocation Options (L1–L12), rules/SRD_CC_v5.2.pdf pp. 72–74.
ELDRITCH_INVOCATIONS: dict[str, InvocationDef] = {
    "pact_of_the_blade": InvocationDef(
        id="pact_of_the_blade",
        label="Pact of the Blade",
        min_level=1,
        description="Bonus Action: bond a melee pact weapon using Charisma for attacks/damage and Necrotic, Psychic, or Radiant damage.",
    ),
    "pact_of_the_chain": InvocationDef(
        id="pact_of_the_chain",
        label="Pact of the Chain",
        min_level=1,
        at_will_spell="find_familiar",
        description="Learn Find Familiar and cast it as a Magic action without expending a spell slot.",
    ),
    "pact_of_the_tome": InvocationDef(
        id="pact_of_the_tome",
        label="Pact of the Tome",
        min_level=1,
        description="Conjure a Book of Shadows granting 3 extra cantrips (Guidance, Thaumaturgy, Vicious Mockery) and 2 L1 rituals (Detect Magic, Identify).",
    ),
    "armor_of_shadows": InvocationDef(
        id="armor_of_shadows",
        label="Armor of Shadows",
        min_level=1,
        at_will_spell="mage_armor",
        description="Cast Mage Armor on yourself without expending a spell slot.",
    ),
    "eldritch_mind": InvocationDef(
        id="eldritch_mind",
        label="Eldritch Mind",
        min_level=1,
        description="Advantage on Constitution saving throws to maintain Concentration.",
    ),
    "agonizing_blast": InvocationDef(
        id="agonizing_blast",
        label="Agonizing Blast",
        min_level=2,
        description="Add your Charisma modifier to damage rolls of Eldritch Blast (or a known damage Warlock cantrip).",
    ),
    "repelling_blast": InvocationDef(
        id="repelling_blast",
        label="Repelling Blast",
        min_level=2,
        description="When you hit a Large or smaller creature with Eldritch Blast, push it up to 10 feet away from you.",
    ),
    "eldritch_spear": InvocationDef(
        id="eldritch_spear",
        label="Eldritch Spear",
        min_level=2,
        description="Increase Eldritch Blast range by 30 × Warlock level feet.",
    ),
    "devils_sight": InvocationDef(
        id="devils_sight",
        label="Devil's Sight",
        min_level=2,
        description="See normally in Dim Light and Darkness (magical and nonmagical) within 120 feet.",
    ),
    "fiendish_vigor": InvocationDef(
        id="fiendish_vigor",
        label="Fiendish Vigor",
        min_level=2,
        at_will_spell="false_life",
        description="Cast False Life on yourself at will without a slot, always gaining the maximum 12 Temporary Hit Points.",
    ),
    "lessons_of_the_first_ones": InvocationDef(
        id="lessons_of_the_first_ones",
        label="Lessons of the First Ones",
        min_level=2,
        description="Gain Alert (or an Origin feat benefit) from eldritch lore.",
    ),
    "mask_of_many_faces": InvocationDef(
        id="mask_of_many_faces",
        label="Mask of Many Faces",
        min_level=2,
        at_will_spell="disguise_self",
        description="Cast Disguise Self without expending a spell slot.",
    ),
    "misty_visions": InvocationDef(
        id="misty_visions",
        label="Misty Visions",
        min_level=2,
        at_will_spell="silent_image",
        description="Cast Silent Image without expending a spell slot.",
    ),
    "otherworldly_leap": InvocationDef(
        id="otherworldly_leap",
        label="Otherworldly Leap",
        min_level=2,
        at_will_spell="jump",
        description="Cast Jump on yourself without expending a spell slot.",
    ),
    "thirsting_blade": InvocationDef(
        id="thirsting_blade",
        label="Thirsting Blade",
        min_level=5,
        requires_invocation="pact_of_the_blade",
        description="Gain Extra Attack (two attacks per Attack action) with your pact weapon.",
    ),
    "eldritch_smite": InvocationDef(
        id="eldritch_smite",
        label="Eldritch Smite",
        min_level=5,
        requires_invocation="pact_of_the_blade",
        description="Once per turn on a pact weapon hit, spend a Pact Magic slot for +(1 + slot level)d8 Force damage and knock Huge or smaller targets Prone.",
    ),
    "ascendant_step": InvocationDef(
        id="ascendant_step",
        label="Ascendant Step",
        min_level=5,
        at_will_spell="levitate",
        description="Cast Levitate on yourself without expending a spell slot.",
    ),
    "gift_of_the_depths": InvocationDef(
        id="gift_of_the_depths",
        label="Gift of the Depths",
        min_level=5,
        description="Breathe underwater, gain Swim Speed equal to Speed, and cast Water Breathing 1/Long Rest without a slot.",
    ),
    "master_of_myriad_forms": InvocationDef(
        id="master_of_myriad_forms",
        label="Master of Myriad Forms",
        min_level=5,
        at_will_spell="alter_self",
        description="Cast Alter Self without expending a spell slot.",
    ),
    "one_with_shadows": InvocationDef(
        id="one_with_shadows",
        label="One with Shadows",
        min_level=5,
        at_will_spell="invisibility",
        description="Cast Invisibility on yourself without a spell slot while in Dim Light or Darkness.",
    ),
    "whispers_of_the_grave": InvocationDef(
        id="whispers_of_the_grave",
        label="Whispers of the Grave",
        min_level=7,
        at_will_spell="speak_with_dead",
        description="Cast Speak with Dead without expending a spell slot.",
    ),
    "lifedrinker": InvocationDef(
        id="lifedrinker",
        label="Lifedrinker",
        min_level=9,
        requires_invocation="pact_of_the_blade",
        description="Once per turn on a pact weapon hit, deal +1d6 Necrotic/Psychic/Radiant damage and optionally spend 1 Hit Point Die to heal.",
    ),
    "gift_of_the_protectors": InvocationDef(
        id="gift_of_the_protectors",
        label="Gift of the Protectors",
        min_level=9,
        requires_invocation="pact_of_the_tome",
        description="1/Long Rest, when reduced to 0 HP without outright death, drop to 1 HP instead.",
    ),
    "visions_of_distant_realms": InvocationDef(
        id="visions_of_distant_realms",
        label="Visions of Distant Realms",
        min_level=9,
        at_will_spell="arcane_eye",
        description="Cast Arcane Eye without expending a spell slot.",
    ),
    "devouring_blade": InvocationDef(
        id="devouring_blade",
        label="Devouring Blade",
        min_level=12,
        requires_invocation="thirsting_blade",
        description="Thirsting Blade grants two extra attacks (three total attacks per Attack action) with your pact weapon.",
    ),
    "witch_sight": InvocationDef(
        id="witch_sight",
        label="Witch Sight",
        min_level=15,
        description="You have Truesight with a range of 30 feet.",
    ),
}

PACT_OF_THE_TOME_SPELLS: tuple[str, ...] = (
    "guidance",
    "thaumaturgy",
    "vicious_mockery",
    "detect_magic",
    "identify",
)


# ---------------------------------------------------------------------------
# Queries & state helpers
# ---------------------------------------------------------------------------


def is_warlock(unit: Any) -> bool:
    return kit_of_kind(getattr(unit, "kind", ""), getattr(unit, "class_kit", getattr(unit, "class_id", ""))) == "warlock"


def pact_slot_profile(level: int) -> tuple[int, int]:
    """Return (slot_count, slot_level) for Warlock Pact Magic at `level` (p. 71)."""
    clamped = max(1, min(20, int(level or 1)))
    row = WARLOCK_TABLE[clamped]
    return row[3], row[4]


def warlock_invocation_count(level: int) -> int:
    clamped = max(1, min(20, int(level or 1)))
    return WARLOCK_TABLE[clamped][0]


def warlock_invocations(unit: Any) -> list[str]:
    """Return list of invocation ids chosen by `unit`."""
    lc = getattr(unit, "level_choices", None)
    if not isinstance(lc, dict):
        return []
    raw = str(lc.get("warlock_invocations", "") or "").strip()
    if not raw:
        return []
    return [tok.strip() for tok in raw.split(",") if tok.strip() in ELDRITCH_INVOCATIONS]


def set_warlock_invocations(unit: Any, invs: Iterable[str]) -> None:
    cleaned = list(dict.fromkeys(i for i in invs if i in ELDRITCH_INVOCATIONS))
    lc = dict(getattr(unit, "level_choices", None) or {})
    if cleaned:
        lc["warlock_invocations"] = ",".join(cleaned)
    else:
        lc.pop("warlock_invocations", None)
    unit.level_choices = lc


def has_invocation(unit: Any, inv_id: str) -> bool:
    return inv_id in warlock_invocations(unit)


def eligible_invocations(unit: Any, level: int, current: Iterable[str] = ()) -> list[str]:
    cur = set(current)
    out = []
    for iid, spec in ELDRITCH_INVOCATIONS.items():
        if level < spec.min_level:
            continue
        if spec.requires_invocation and spec.requires_invocation not in cur:
            continue
        out.append(iid)
    return out


def mystic_arcanum_spell(unit: Any, rank: int) -> str:
    pool = MYSTIC_ARCANUM_POOLS.get(rank, ())
    if not pool:
        return ""
    lc = getattr(unit, "level_choices", None) or {}
    val = str(lc.get(f"mystic_arcanum_{rank}", "") or "").strip()
    return val if val in pool else ""


def mystic_arcanum_l6(unit: Any) -> str:
    return mystic_arcanum_spell(unit, 6)


def mystic_arcanum_l7(unit: Any) -> str:
    return mystic_arcanum_spell(unit, 7)


def mystic_arcanum_l8(unit: Any) -> str:
    return mystic_arcanum_spell(unit, 8)


def mystic_arcanum_l9(unit: Any) -> str:
    return mystic_arcanum_spell(unit, 9)


def mystic_arcanum_rank_for(unit: Any, spell_id: str) -> int | None:
    lvl = int(getattr(unit, "class_level", 1) or 1)
    for rank, unlock in MYSTIC_ARCANUM_UNLOCK_LEVEL.items():
        if lvl >= unlock and spell_id == mystic_arcanum_spell(unit, rank):
            return rank
    return None


def fiendish_resilience_type(unit: Any) -> str:
    if not (is_warlock(unit) and getattr(unit, "class_level", 1) >= 10 and is_subclass(unit, "warlock", "fiend_patron")):
        return ""
    lc = getattr(unit, "level_choices", None) or {}
    val = str(lc.get("fiendish_resilience", "") or "").strip().lower()
    return val if val in FIENDISH_RESILIENCE_TYPES else "fire"


def warlock_damage_resistances(unit: Any) -> set[str]:
    res = fiendish_resilience_type(unit)
    return {res} if res else set()


def eldritch_blast_beams(level: int) -> int:
    """Eldritch Blast (p. 127): 1 beam, L5 2 beams, L11 3 beams, L17 4 beams."""
    if level >= 17:
        return 4
    if level >= 11:
        return 3
    if level >= 5:
        return 2
    return 1


def eldritch_blast_range_feet(unit: Unit) -> int:
    """120 ft base; Eldritch Spear adds 30 × Warlock level ft (p. 73)."""
    base = 120
    if is_warlock(unit) and has_invocation(unit, "eldritch_spear"):
        return base + 30 * max(1, unit.class_level)
    return base


def agonizing_blast_bonus(unit: Unit, ability_id: str) -> int:
    """Agonizing Blast (p. 72): +CHA mod to Eldritch Blast (or Warlock damage cantrip)."""
    if not (is_warlock(unit) and has_invocation(unit, "agonizing_blast")):
        return 0
    if ability_id in {"eldritch_blast", "chill_touch", "poison_spray", "true_strike"}:
        return ability_modifier(unit.charisma)
    return 0


def pact_blade_active(unit: Unit) -> bool:
    return is_warlock(unit) and has_invocation(unit, "pact_of_the_blade")


def pact_blade_damage_type(unit: Unit) -> str:
    lc = getattr(unit, "level_choices", None) or {}
    val = str(lc.get("pact_blade_damage_type", "normal") or "normal").strip().lower()
    return val if val in PACT_BLADE_DAMAGE_TYPES else "normal"


def apply_pact_blade_to_unit(unit: Unit) -> None:
    """Pact of the Blade (p. 74): melee attacks use CHA if higher than STR/DEX."""
    if not pact_blade_active(unit):
        return
    if unit.attack_kind != "melee":
        return
    cha_mod = ability_modifier(unit.charisma)
    cur_mod = unit.damage_modifier
    if cha_mod > cur_mod:
        diff = cha_mod - cur_mod
        unit.attack_bonus += diff
        unit.damage_modifier = cha_mod
        unit.melee_attack = unit.attack_bonus
        unit.melee_damage = cha_mod
    dt = pact_blade_damage_type(unit)
    if dt != "normal":
        unit.damage_type = dt


def warlock_extra_attack_limit(unit: Unit) -> int:
    """Thirsting Blade (L5) = 2 attacks; Devouring Blade (L12) = 3 attacks (pp. 72, 74)."""
    if not pact_blade_active(unit):
        return 1
    if unit.class_level >= 12 and has_invocation(unit, "devouring_blade"):
        return 3
    if unit.class_level >= 5 and has_invocation(unit, "thirsting_blade"):
        return 2
    return 1


def warlock_at_will_spells(unit: Unit) -> set[str]:
    """Spells castable without expending a spell slot via Eldritch Invocations."""
    if not is_warlock(unit):
        return set()
    out: set[str] = set()
    for inv_id in warlock_invocations(unit):
        spec = ELDRITCH_INVOCATIONS[inv_id]
        if spec.at_will_spell:
            out.add(spec.at_will_spell)
    return out


def warlock_free_cast_available(unit: Unit, spell_id: str) -> bool:
    """True when `unit` can cast `spell_id` without spending a slot via Warlock features."""
    if not is_warlock(unit):
        return False
    if spell_id in warlock_at_will_spells(unit):
        if spell_id == "invisibility" and has_invocation(unit, "one_with_shadows"):
            return True
        return True
    arc_rank = mystic_arcanum_rank_for(unit, spell_id)
    if arc_rank is not None and unit.feature_uses.get(f"mystic_arcanum_{arc_rank}", 0) > 0:
        return True
    if spell_id == "water_breathing" and has_invocation(unit, "gift_of_the_depths") and unit.feature_uses.get("gift_of_the_depths", 0) > 0:
        return True
    if spell_id == "contact_other_plane" and unit.class_level >= 9 and unit.feature_uses.get("contact_patron", 0) > 0:
        return True
    return False


def consume_warlock_free_cast(unit: Unit, spell_id: str) -> bool:
    """Spend a Warlock free-cast invocation/arcanum/patron charge if applicable."""
    if not is_warlock(unit):
        return False
    if spell_id in warlock_at_will_spells(unit):
        return True
    arc_rank = mystic_arcanum_rank_for(unit, spell_id)
    if arc_rank is not None and unit.feature_uses.get(f"mystic_arcanum_{arc_rank}", 0) > 0:
        unit.feature_uses[f"mystic_arcanum_{arc_rank}"] -= 1
        return True
    if spell_id == "water_breathing" and has_invocation(unit, "gift_of_the_depths") and unit.feature_uses.get("gift_of_the_depths", 0) > 0:
        unit.feature_uses["gift_of_the_depths"] -= 1
        return True
    if spell_id == "contact_other_plane" and unit.class_level >= 9 and unit.feature_uses.get("contact_patron", 0) > 0:
        unit.feature_uses["contact_patron"] -= 1
        return True
    return False


def warlock_always_prepared(unit: Any, level: int | None = None) -> list[str]:
    """Always-prepared spells from Fiend Patron, Invocations, Contact Patron, and Mystic Arcanum."""
    if not is_warlock(unit):
        return []
    lvl = int(level if level is not None else getattr(unit, "class_level", 1) or 1)
    out: list[str] = []
    if lvl >= 3 and getattr(unit, "subclass", "") in {"fiend_patron", ""}:
        if lvl >= 3:
            out.extend(FIEND_SPELLS_L3)
        if lvl >= 5:
            out.extend(FIEND_SPELLS_L5)
        if lvl >= 7:
            out.extend(FIEND_SPELLS_L7)
        if lvl >= 9:
            out.extend(FIEND_SPELLS_L9)
    if lvl >= 9:
        out.append("contact_other_plane")
    for rank, unlock in MYSTIC_ARCANUM_UNLOCK_LEVEL.items():
        arc = mystic_arcanum_spell(unit, rank)
        if lvl >= unlock and arc:
            out.append(arc)
    for inv_id in warlock_invocations(unit):
        spec = ELDRITCH_INVOCATIONS[inv_id]
        if spec.at_will_spell:
            out.append(spec.at_will_spell)
        if inv_id == "pact_of_the_tome":
            out.extend(PACT_OF_THE_TOME_SPELLS)
        if inv_id == "gift_of_the_depths":
            out.append("water_breathing")
    return list(dict.fromkeys(out))


def warlock_feature_capacity(unit: Unit) -> dict[str, int]:
    if not is_warlock(unit):
        return {}
    caps: dict[str, int] = {}
    if unit.class_level >= 2:
        caps["magical_cunning"] = 1
    if unit.class_level >= 6 and is_subclass(unit, "warlock", "fiend_patron"):
        caps["dark_ones_own_luck"] = max(1, ability_modifier(unit.charisma))
    if unit.class_level >= 9:
        caps["contact_patron"] = 1
    if unit.class_level >= 14 and is_subclass(unit, "warlock", "fiend_patron"):
        caps["hurl_through_hell"] = 1
    for rank, unlock in MYSTIC_ARCANUM_UNLOCK_LEVEL.items():
        if unit.class_level >= unlock and mystic_arcanum_spell(unit, rank):
            caps[f"mystic_arcanum_{rank}"] = 1
    if has_invocation(unit, "gift_of_the_depths"):
        caps["gift_of_the_depths"] = 1
    if has_invocation(unit, "gift_of_the_protectors"):
        caps["gift_of_the_protectors"] = 1
    return caps


def warlock_granted_abilities(unit: Unit) -> list[str]:
    if not is_warlock(unit):
        return []
    out: list[str] = []
    if unit.class_level >= 2:
        out.append("magical_cunning")
    if has_invocation(unit, "pact_of_the_blade"):
        out.append("pact_of_the_blade")
    if unit.class_level >= 10 and is_subclass(unit, "warlock", "fiend_patron"):
        out.append("fiendish_resilience")
    out.extend(warlock_always_prepared(unit))
    return list(dict.fromkeys(out))


def sync_warlock_traits(unit: Unit) -> None:
    """Sync Warlock passive senses, resistances, Pact of the Blade, and abilities."""
    if not is_warlock(unit):
        return
    if has_invocation(unit, "devils_sight"):
        unit.darkvision_feet = max(unit.darkvision_feet, 120)
        if "devils_sight" not in unit.senses:
            unit.senses = [*unit.senses, "devils_sight"]
    if has_invocation(unit, "witch_sight") and "truesight_30" not in unit.senses:
        unit.senses = [*unit.senses, "truesight_30"]
    for res in warlock_damage_resistances(unit):
        if res not in unit.damage_resistances:
            unit.damage_resistances = [*unit.damage_resistances, res]
    apply_pact_blade_to_unit(unit)
    for aid in warlock_granted_abilities(unit):
        if aid not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, aid]
    for key, cap in warlock_feature_capacity(unit).items():
        if key not in unit.feature_uses:
            unit.feature_uses[key] = cap


def recover_warlock_short_rest(unit: Unit) -> None:
    """Short Rest: restore ALL Pact Magic spell slots (SRD p. 71)."""
    if not is_warlock(unit) or unit.dead or unit.hp <= 0:
        return
    _count, pact_rank = pact_slot_profile(unit.class_level)
    setattr(unit, f"spell_slots_{pact_rank}", getattr(unit, f"spell_slots_{pact_rank}_max"))


def recover_warlock_long_rest(unit: Unit) -> None:
    """Long Rest: restore Pact slots, Magical Cunning, Dark One's Own Luck, Arcanum, Patron."""
    if not is_warlock(unit) or unit.dead or unit.hp <= 0:
        return
    recover_warlock_short_rest(unit)
    for key, cap in warlock_feature_capacity(unit).items():
        unit.feature_uses[key] = cap


def magical_cunning_regain_count(unit: Unit) -> int:
    """Level 2 Magical Cunning (p. 72): half max Pact slots (round up); Level 20 Eldritch Master: all."""
    max_slots, _rank = pact_slot_profile(unit.class_level)
    if unit.class_level >= 20:
        return max_slots
    return ceil(max_slots / 2)


# ---------------------------------------------------------------------------
# Catalog registration (6 new SRD spells + Warlock features)
# ---------------------------------------------------------------------------


def install_c5_warlock_abilities(abilities_map: dict, ability_cls) -> None:
    """Register the 6 new SRD 5.2 spells and Warlock active features into ABILITIES."""
    specs = [
        ability_cls(
            id="eldritch_blast",
            label="Eldritch Blast",
            kind="cantrip",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=4,
            target_filter="hostile",
            multi_confirm=False,
            icon="eldritch_blast",
            delivery="projectile",
            projectile_asset="mage_bolt",
            requires_los=True,
            requires_seen=False,
            description=(
                "Evocation Cantrip (Warlock, SRD 5.2 p. 127). Range 120 ft. Hurl crackling Force "
                "beams: 1 beam (L1), 2 beams (L5), 3 beams (L11), 4 beams (L17). Ranged spell attack "
                "per beam, 1d10 Force damage (+CHA with Agonizing Blast; push 10 ft with Repelling Blast)."
            ),
        ),
        ability_cls(
            id="hex",
            label="Hex",
            kind="spell",
            cost="bonus",
            slot_level=1,
            concentration=True,
            duration_rounds=600,
            range_feet=90,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="hex",
            delivery="buff",
            requires_los=True,
            requires_seen=True,
            description=(
                "Level 1 Enchantment (Warlock, SRD 5.2 p. 140). Bonus Action, 90 ft, Conc 1h+. "
                "Curse a visible creature: +1d6 Necrotic damage on every attack hit and Disadvantage "
                "on ability checks of a chosen ability. Bonus Action transfer when it drops to 0 HP."
            ),
        ),
        ability_cls(
            id="transfer_hex",
            label="Transfer Hex",
            kind="spell",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=90,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="hex",
            delivery="buff",
            requires_los=True,
            requires_seen=True,
            description=(
                "Hex follow-up (SRD 5.2 p. 140). Bonus Action without a slot: move your active "
                "Hex curse to a new visible creature within 90 feet after the previous target fell."
            ),
        ),
        ability_cls(
            id="hellish_rebuke",
            label="Hellish Rebuke",
            kind="spell",
            cost="reaction",
            slot_level=1,
            concentration=False,
            duration_rounds=0,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="hellish_rebuke",
            delivery="column",
            save_ability="DEX",
            requires_los=True,
            requires_seen=True,
            description=(
                "Level 1 Evocation (Warlock / Infernal Tiefling L3, SRD 5.2 p. 140). Reaction "
                "when damaged by a visible creature within 60 ft: DEX save, 2d10 Fire (+1d10/slot "
                "above 1st), half on success. Offered automatically when damaged."
            ),
        ),
        ability_cls(
            id="phantasmal_force",
            label="Phantasmal Force",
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
            icon="phantasmal_force",
            delivery="column",
            save_ability="INT",
            requires_los=True,
            requires_seen=True,
            description=(
                "Level 2 Illusion (Bard, Sorcerer, Wizard, SRD 5.2 pp. 151–152). 60 ft, Conc 1 min. "
                "INT save or suffer a terrifying mind phantasm dealing 2d8 Psychic damage immediately "
                "and 2d8 Psychic on each of your turns until dispelled or studied (INT Investigation)."
            ),
        ),
        ability_cls(
            id="contact_other_plane",
            label="Contact Other Plane",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="contact_other_plane",
            delivery="buff",
            disabled_reason="Cast outside combat (1-minute or Ritual casting time; Contact Patron auto-succeeds).",
            description=(
                "Level 5 Divination Ritual (Warlock, Wizard, SRD 5.2 p. 119). Contact a planar "
                "intelligence (DC 15 INT save or 6d6 Psychic + Incapacitated; Warlock L9 Contact "
                "Patron casts 1/LR free and automatically succeeds)."
            ),
        ),
        ability_cls(
            id="geas",
            label="Geas",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=False,
            duration_rounds=432000,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="geas",
            delivery="buff",
            disabled_reason="Geas takes 1 minute to cast, so it cannot be cast in combat.",
            save_ability="WIS",
            requires_los=True,
            requires_seen=True,
            description=(
                "Level 5 Enchantment (Bard, Cleric, Druid, Paladin, Wizard, Fiend L9, SRD 5.2 p. 135). "
                "1 minute, outside combat: choose a creature within 60 ft and a command. WIS save or "
                "Charmed for 30 days; defying the command deals 5d10 Psychic damage, once each day. "
                "Ended by Remove Curse or Greater Restoration."
            ),
        ),
        ability_cls(
            id="magical_cunning",
            label="Magical Cunning",
            kind="class_feature",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="magical_cunning",
            delivery="buff",
            resource="magical_cunning",
            resource_cost=1,
            description=(
                "Warlock Level 2 (SRD 5.2 p. 72). 1/Long Rest: perform an esoteric rite to regain "
                "up to half your maximum Pact Magic spell slots (rounded up)."
            ),
        ),
        ability_cls(
            id="pact_of_the_blade",
            label="Pact of the Blade",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="pact_of_the_blade",
            delivery="buff",
            description=(
                "Warlock Invocation (SRD 5.2 p. 74). Bonus Action: switch your bonded pact weapon's "
                "damage type between Normal, Necrotic, Psychic, and Radiant (uses Charisma)."
            ),
        ),
        ability_cls(
            id="fiendish_resilience",
            label="Fiendish Resilience",
            kind="class_feature",
            cost="free",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="fiendish_resilience",
            delivery="buff",
            description=(
                "Fiend Patron Level 10 (SRD 5.2 p. 76). Choose one non-Force damage type on a "
                "Short or Long Rest to gain Resistance to that damage type."
            ),
        ),
    ]
    for spec in specs:
        abilities_map[spec.id] = spec


def warlock_disabled_reason(caster: Unit, ability, units: Iterable[Unit]) -> str | None:
    aid = ability.id
    if aid == "hellish_rebuke":
        return "Hellish Rebuke triggers automatically as a Reaction when a visible creature within 60 feet damages you."
    if aid == "transfer_hex":
        if caster.concentrating_ability != "hex":
            return "Hex is not active."
        if caster.concentration_target_ids:
            return "Current Hex target is still standing."
    if aid == "magical_cunning":
        if not is_warlock(caster) or caster.class_level < 2:
            return "Magical Cunning requires Warlock level 2."
        max_slots, rank = pact_slot_profile(caster.class_level)
        if getattr(caster, f"spell_slots_{rank}", 0) >= max_slots:
            return "Pact Magic spell slots are already full."
    if aid == "pact_of_the_blade" and not pact_blade_active(caster):
        return "Requires the Pact of the Blade invocation."
    if aid == "fiendish_resilience":
        if not (is_warlock(caster) and caster.class_level >= 10 and is_subclass(caster, "warlock", "fiend_patron")):
            return "Requires Fiend Patron Warlock level 10."
    return None
