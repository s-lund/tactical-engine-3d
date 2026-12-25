"""C5 Level 4, Level 5, and Level 6 SRD 5.2 spells — pure rules, catalog, and factories.

Canonical source: Spell Descriptions (pp. 108–173), Cleric → Life Domain Spells
(p. 40), Druid → Circle of the Land Spells (p. 46), Paladin → Oath of Devotion
Spells (p. 58), Sorcerer → Draconic Spells (p. 70), and Monsters → Animals
(pp. 343–360), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

All 52 spells (20 Level 4, 18 Level 5, 14 Level 6) including all 16 mandatory
L7/L9 subclass always-prepared grants are verified directly against
rules/SRD_CC_v5.2.pdf.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from models import Unit, Vec3
from srd.c5_l3_spells import cube_cells, emanation_cells, line_cells, sphere_cells

# ---------------------------------------------------------------------------
# Spell rosters (52 total: 20 L4 + 18 L5 + 14 L6)
# ---------------------------------------------------------------------------

L4_SPELLS: tuple[str, ...] = (
    # Mandatory L7 subclass grants (8)
    "aura_of_life",
    "death_ward",
    "blight",
    "ice_storm",
    "freedom_of_movement",
    "polymorph",
    "arcane_eye",
    "charm_monster",
    # Iconic Level 4 spells (12)
    "banishment",
    "black_tentacles",
    "confusion",
    "dimension_door",
    "fire_shield",
    "greater_invisibility",
    "guardian_of_faith",
    "phantasmal_killer",
    "resilient_sphere",
    "stoneskin",
    "vitriolic_sphere",
    "wall_of_fire",
)

L5_SPELLS: tuple[str, ...] = (
    # Mandatory L9 subclass grants (8)
    "greater_restoration",
    "mass_cure_wounds",
    "wall_of_stone",
    "cone_of_cold",
    "tree_stride",
    "insect_plague",
    "legend_lore",
    "summon_dragon",
    # Iconic Level 5 spells (10)
    "cloudkill",
    "contagion",
    "dominate_person",
    "flame_strike",
    "hold_monster",
    "raise_dead",
    "wall_of_force",
    "dispel_evil_and_good",
    "animate_objects",
    "telekinesis",
)

L6_SPELLS: tuple[str, ...] = (
    "blade_barrier",
    "chain_lightning",
    "circle_of_death",
    "disintegrate",
    "globe_of_invulnerability",
    "harm",
    "heal",
    "heroes_feast",
    "irresistible_dance",
    "sunbeam",
    "true_seeing",
    "freezing_sphere",
    "eyebite",
    "wall_of_thorns",
)

L4_L6_SPELLS: frozenset[str] = frozenset(L4_SPELLS + L5_SPELLS + L6_SPELLS)
L4_L6_ICON_IDS: tuple[str, ...] = L4_SPELLS + L5_SPELLS + L6_SPELLS

L4_L6_FOLLOWUPS: frozenset[str] = frozenset({
    "sunbeam_bolt",
    "eyebite_gaze",
    "dragon_rend",
    "dragon_breath",
    "command_animated_object",
    "animated_object_slam",
    "dispel_break_enchantment",
    "dispel_dismissal",
    "telekinesis_exert",
    "tree_stride_step",
    "black_tentacles_escape",
    "irresistible_dance_collect",
    "freezing_sphere_hurl",
})

L4_L6_AREAS: frozenset[str] = frozenset({
    "ice_storm",
    "black_tentacles",
    "confusion",
    "dimension_door",
    "guardian_of_faith",
    "vitriolic_sphere",
    "wall_of_fire",
    "mass_cure_wounds",
    "wall_of_stone",
    "cone_of_cold",
    "insect_plague",
    "summon_dragon",
    "cloudkill",
    "flame_strike",
    "wall_of_force",
    "animate_objects",
    "blade_barrier",
    "wall_of_thorns",
    "circle_of_death",
    "sunbeam",
    "sunbeam_bolt",
    "freezing_sphere",
    "freezing_sphere_hurl",
    "tree_stride_step",
    "dragon_breath",
})

L4_L6_EXPLORATION_SPELLS: frozenset[str] = frozenset({
    "greater_restoration",
    "mass_cure_wounds",
    "heal",
    "raise_dead",
    "heroes_feast",
    "arcane_eye",
    "legend_lore",
    "tree_stride",
    "freedom_of_movement",
    "death_ward",
    "true_seeing",
    "aura_of_life",
})

# ---------------------------------------------------------------------------
# Class spell lists (format matches engine-backend/srd/spell_lists.json)
# Verified directly against Spell Descriptions, rules/SRD_CC_v5.2.pdf.
# ---------------------------------------------------------------------------

L4_L6_SPELL_LISTS: dict[str, dict[str, Any]] = {
    # Level 4 (20)
    "aura_of_life": {"name": "Aura of Life", "level": 4, "school": "abjuration", "classes": ["cleric", "paladin"]},
    "death_ward": {"name": "Death Ward", "level": 4, "school": "abjuration", "classes": ["cleric", "paladin"]},
    "blight": {"name": "Blight", "level": 4, "school": "necromancy", "classes": ["druid", "sorcerer", "warlock", "wizard"]},
    "ice_storm": {"name": "Ice Storm", "level": 4, "school": "evocation", "classes": ["druid", "sorcerer", "wizard"]},
    "freedom_of_movement": {"name": "Freedom of Movement", "level": 4, "school": "abjuration", "classes": ["bard", "cleric", "druid", "ranger"]},
    "polymorph": {"name": "Polymorph", "level": 4, "school": "transmutation", "classes": ["bard", "druid", "sorcerer", "wizard"]},
    "arcane_eye": {"name": "Arcane Eye", "level": 4, "school": "divination", "classes": ["wizard"]},
    "charm_monster": {"name": "Charm Monster", "level": 4, "school": "enchantment", "classes": ["bard", "druid", "sorcerer", "warlock", "wizard"]},
    "banishment": {"name": "Banishment", "level": 4, "school": "abjuration", "classes": ["cleric", "paladin", "sorcerer", "warlock", "wizard"]},
    "black_tentacles": {"name": "Black Tentacles", "level": 4, "school": "conjuration", "classes": ["wizard"]},
    "confusion": {"name": "Confusion", "level": 4, "school": "enchantment", "classes": ["bard", "druid", "sorcerer", "wizard"]},
    "dimension_door": {"name": "Dimension Door", "level": 4, "school": "conjuration", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "fire_shield": {"name": "Fire Shield", "level": 4, "school": "evocation", "classes": ["druid", "sorcerer", "wizard"]},
    "greater_invisibility": {"name": "Greater Invisibility", "level": 4, "school": "illusion", "classes": ["bard", "sorcerer", "wizard"]},
    "guardian_of_faith": {"name": "Guardian of Faith", "level": 4, "school": "conjuration", "classes": ["cleric"]},
    "phantasmal_killer": {"name": "Phantasmal Killer", "level": 4, "school": "illusion", "classes": ["bard", "wizard"]},
    "resilient_sphere": {"name": "Resilient Sphere", "level": 4, "school": "abjuration", "classes": ["wizard"]},
    "stoneskin": {"name": "Stoneskin", "level": 4, "school": "transmutation", "classes": ["druid", "ranger", "sorcerer", "wizard"]},
    "vitriolic_sphere": {"name": "Vitriolic Sphere", "level": 4, "school": "evocation", "classes": ["sorcerer", "wizard"]},
    "wall_of_fire": {"name": "Wall of Fire", "level": 4, "school": "evocation", "classes": ["druid", "sorcerer", "wizard"]},
    # Level 5 (18)
    "greater_restoration": {"name": "Greater Restoration", "level": 5, "school": "abjuration", "classes": ["bard", "cleric", "druid", "paladin", "ranger"]},
    "mass_cure_wounds": {"name": "Mass Cure Wounds", "level": 5, "school": "abjuration", "classes": ["bard", "cleric", "druid"]},
    "wall_of_stone": {"name": "Wall of Stone", "level": 5, "school": "evocation", "classes": ["druid", "sorcerer", "wizard"]},
    "cone_of_cold": {"name": "Cone of Cold", "level": 5, "school": "evocation", "classes": ["druid", "sorcerer", "wizard"]},
    "tree_stride": {"name": "Tree Stride", "level": 5, "school": "conjuration", "classes": ["druid", "ranger"]},
    "insect_plague": {"name": "Insect Plague", "level": 5, "school": "conjuration", "classes": ["cleric", "druid", "sorcerer"]},
    "legend_lore": {"name": "Legend Lore", "level": 5, "school": "divination", "classes": ["bard", "cleric", "wizard"]},
    "summon_dragon": {"name": "Summon Dragon", "level": 5, "school": "conjuration", "classes": ["wizard"]},
    "cloudkill": {"name": "Cloudkill", "level": 5, "school": "conjuration", "classes": ["sorcerer", "wizard"]},
    "contagion": {"name": "Contagion", "level": 5, "school": "necromancy", "classes": ["cleric", "druid"]},
    "dominate_person": {"name": "Dominate Person", "level": 5, "school": "enchantment", "classes": ["bard", "sorcerer", "wizard"]},
    "flame_strike": {"name": "Flame Strike", "level": 5, "school": "evocation", "classes": ["cleric"]},
    "hold_monster": {"name": "Hold Monster", "level": 5, "school": "enchantment", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "raise_dead": {"name": "Raise Dead", "level": 5, "school": "necromancy", "classes": ["bard", "cleric", "paladin"]},
    "wall_of_force": {"name": "Wall of Force", "level": 5, "school": "evocation", "classes": ["wizard"]},
    "dispel_evil_and_good": {"name": "Dispel Evil and Good", "level": 5, "school": "abjuration", "classes": ["cleric", "paladin"]},
    "animate_objects": {"name": "Animate Objects", "level": 5, "school": "transmutation", "classes": ["bard", "sorcerer", "wizard"]},
    "telekinesis": {"name": "Telekinesis", "level": 5, "school": "transmutation", "classes": ["sorcerer", "wizard"]},
    # Level 6 (14)
    "blade_barrier": {"name": "Blade Barrier", "level": 6, "school": "evocation", "classes": ["cleric"]},
    "chain_lightning": {"name": "Chain Lightning", "level": 6, "school": "evocation", "classes": ["sorcerer", "wizard"]},
    "circle_of_death": {"name": "Circle of Death", "level": 6, "school": "necromancy", "classes": ["sorcerer", "warlock", "wizard"]},
    "disintegrate": {"name": "Disintegrate", "level": 6, "school": "transmutation", "classes": ["sorcerer", "wizard"]},
    "globe_of_invulnerability": {"name": "Globe of Invulnerability", "level": 6, "school": "abjuration", "classes": ["sorcerer", "wizard"]},
    "harm": {"name": "Harm", "level": 6, "school": "necromancy", "classes": ["cleric"]},
    "heal": {"name": "Heal", "level": 6, "school": "abjuration", "classes": ["cleric", "druid"]},
    "heroes_feast": {"name": "Heroes' Feast", "level": 6, "school": "conjuration", "classes": ["bard", "cleric", "druid"]},
    "irresistible_dance": {"name": "Irresistible Dance", "level": 6, "school": "enchantment", "classes": ["bard", "wizard"]},
    "sunbeam": {"name": "Sunbeam", "level": 6, "school": "evocation", "classes": ["cleric", "druid", "sorcerer", "wizard"]},
    "true_seeing": {"name": "True Seeing", "level": 6, "school": "divination", "classes": ["bard", "cleric", "sorcerer", "warlock", "wizard"]},
    "freezing_sphere": {"name": "Freezing Sphere", "level": 6, "school": "evocation", "classes": ["sorcerer", "wizard"]},
    "eyebite": {"name": "Eyebite", "level": 6, "school": "necromancy", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "wall_of_thorns": {"name": "Wall of Thorns", "level": 6, "school": "conjuration", "classes": ["druid"]},
}

# ---------------------------------------------------------------------------
# Subclass Always-Prepared Grants (L7 & L9 full casters; L9/L13/L17 Paladin)
# Life Domain Spells p. 40; Circle of the Land Spells p. 46;
# Oath of Devotion Spells p. 58; Draconic Spells p. 70, rules/SRD_CC_v5.2.pdf.
# ---------------------------------------------------------------------------

L4_L6_SUBCLASS_GRANTS: dict[str, dict[Any, tuple[str, ...]]] = {
    "life_domain": {
        7: ("aura_of_life", "death_ward"),
        9: ("greater_restoration", "mass_cure_wounds"),
    },
    "circle_of_the_land": {
        ("arid", 7): ("blight",),
        ("arid", 9): ("wall_of_stone",),
        ("polar", 7): ("ice_storm",),
        ("polar", 9): ("cone_of_cold",),
        ("temperate", 7): ("freedom_of_movement",),
        ("temperate", 9): ("tree_stride",),
        ("tropical", 7): ("polymorph",),
        ("tropical", 9): ("insect_plague",),
    },
    "draconic_sorcery": {
        7: ("arcane_eye", "charm_monster"),
        9: ("legend_lore", "summon_dragon"),
    },
    # Oath of Devotion (p. 58): Paladin is a half-caster so L9 grants L3 spells;
    # L13 grants L4 spells and L17 grants L5 spells (included for completeness).
    "oath_of_devotion": {
        9: ("beacon_of_hope", "dispel_magic"),
        13: ("freedom_of_movement", "guardian_of_faith"),
        17: ("commune", "flame_strike"),
    },
}


def subclass_l4_l6_grants(
    class_kit: str,
    subclass: str,
    class_level: int,
    *,
    land_type: str = "",
) -> tuple[str, ...]:
    """Return always-prepared L7/L9 (and Devotion L9+) subclass spells unlocked by class_level."""
    kit = (class_kit or "").strip().lower()
    sub = (subclass or "").strip().lower()
    out: list[str] = []
    if kit == "cleric" and sub == "life_domain":
        for req_lvl, spells in L4_L6_SUBCLASS_GRANTS["life_domain"].items():
            if class_level >= req_lvl:
                out.extend(spells)
    elif kit == "druid" and sub == "circle_of_the_land":
        terrain = (land_type or "temperate").strip().lower()
        for (land, req_lvl), spells in L4_L6_SUBCLASS_GRANTS["circle_of_the_land"].items():
            if land == terrain and class_level >= req_lvl:
                out.extend(spells)
    elif kit == "sorcerer" and sub == "draconic_sorcery":
        for req_lvl, spells in L4_L6_SUBCLASS_GRANTS["draconic_sorcery"].items():
            if class_level >= req_lvl:
                out.extend(spells)
    elif kit == "paladin" and sub == "oath_of_devotion":
        for req_lvl, spells in L4_L6_SUBCLASS_GRANTS["oath_of_devotion"].items():
            if class_level >= req_lvl:
                out.extend(spells)
    return tuple(out)


# ---------------------------------------------------------------------------
# Detailed SRD 5.2 Spell Specifications (all 52 C5 spells)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SpellSpec:
    id: str
    name: str
    level: int
    school: str
    srd_page: int
    casting_time: str
    range_feet: int
    components: str
    material_cost_gp: int
    material_consumed: bool
    concentration: bool
    duration_rounds: int
    save_ability: str | None
    damage_dice: str
    damage_type: str
    upcast_scaling: str
    exploration_consumer: bool
    combat_mode: str


L4_L6_SPELL_SPECS: dict[str, SpellSpec] = {
    # --- Level 4 (20) ---
    "aura_of_life": SpellSpec(
        "aura_of_life", "Aura of Life", 4, "abjuration", 111, "Action", 0, "V", 0, False,
        True, 100, None, "", "", "", True, "emanation_buff",
    ),
    "death_ward": SpellSpec(
        "death_ward", "Death Ward", 4, "abjuration", 122, "Action", 5, "V, S", 0, False,
        False, 4800, None, "", "", "", True, "single_buff",
    ),
    "blight": SpellSpec(
        "blight", "Blight", 4, "necromancy", 113, "Action", 30, "V, S", 0, False,
        False, 0, "CON", "8d8", "necrotic", "+1d8 per slot above 4", False, "single_save",
    ),
    "ice_storm": SpellSpec(
        "ice_storm", "Ice Storm", 4, "evocation", 141, "Action", 300, "V, S, M", 0, False,
        False, 1, "DEX", "2d10+4d6", "bludgeoning/cold", "+1d10 bludgeoning per slot above 4", False, "area_burst",
    ),
    "freedom_of_movement": SpellSpec(
        "freedom_of_movement", "Freedom of Movement", 4, "abjuration", 134, "Action", 5, "V, S, M", 0, False,
        False, 600, None, "", "", "+1 creature per slot above 4", True, "single_buff",
    ),
    "polymorph": SpellSpec(
        "polymorph", "Polymorph", 4, "transmutation", 153, "Action", 60, "V, S, M", 0, False,
        True, 600, "WIS", "", "", "", False, "transform",
    ),
    "arcane_eye": SpellSpec(
        "arcane_eye", "Arcane Eye", 4, "divination", 110, "Action", 30, "V, S, M", 0, False,
        True, 600, None, "", "", "", True, "scout_utility",
    ),
    "charm_monster": SpellSpec(
        "charm_monster", "Charm Monster", 4, "enchantment", 114, "Action", 30, "V, S", 0, False,
        False, 600, "WIS", "", "", "+1 creature per slot above 4", False, "single_save_control",
    ),
    "banishment": SpellSpec(
        "banishment", "Banishment", 4, "abjuration", 112, "Action", 30, "V, S, M", 0, False,
        True, 10, "CHA", "", "", "+1 creature per slot above 4", False, "banish",
    ),
    "black_tentacles": SpellSpec(
        "black_tentacles", "Black Tentacles", 4, "conjuration", 113, "Action", 90, "V, S, M", 0, False,
        True, 10, "STR", "3d6", "bludgeoning", "", False, "persistent_area",
    ),
    "confusion": SpellSpec(
        "confusion", "Confusion", 4, "enchantment", 117, "Action", 90, "V, S, M", 0, False,
        True, 10, "WIS", "", "", "+5-ft radius per slot above 4", False, "area_control",
    ),
    "dimension_door": SpellSpec(
        "dimension_door", "Dimension Door", 4, "conjuration", 123, "Action", 500, "V", 0, False,
        False, 0, None, "", "", "", False, "teleport",
    ),
    "fire_shield": SpellSpec(
        "fire_shield", "Fire Shield", 4, "evocation", 132, "Action", 0, "V, S, M", 0, False,
        False, 100, None, "2d8", "fire/cold", "", False, "self_buff",
    ),
    "greater_invisibility": SpellSpec(
        "greater_invisibility", "Greater Invisibility", 4, "illusion", 137, "Action", 5, "V, S", 0, False,
        True, 10, None, "", "", "", False, "single_buff",
    ),
    "guardian_of_faith": SpellSpec(
        "guardian_of_faith", "Guardian of Faith", 4, "conjuration", 137, "Action", 30, "V", 0, False,
        False, 4800, "DEX", "20", "radiant", "", False, "persistent_guardian",
    ),
    "phantasmal_killer": SpellSpec(
        "phantasmal_killer", "Phantasmal Killer", 4, "illusion", 152, "Action", 120, "V, S", 0, False,
        True, 10, "WIS", "4d10", "psychic", "+1d10 per slot above 4", False, "single_save_dot",
    ),
    "resilient_sphere": SpellSpec(
        "resilient_sphere", "Resilient Sphere", 4, "abjuration", 158, "Action", 30, "V, S, M", 0, False,
        True, 10, "DEX", "", "", "", False, "single_enclose",
    ),
    "stoneskin": SpellSpec(
        "stoneskin", "Stoneskin", 4, "transmutation", 165, "Action", 5, "V, S, M", 100, True,
        True, 600, None, "", "", "", False, "single_buff",
    ),
    "vitriolic_sphere": SpellSpec(
        "vitriolic_sphere", "Vitriolic Sphere", 4, "evocation", 172, "Action", 150, "V, S, M", 0, False,
        False, 0, "DEX", "10d4+5d4", "acid", "+2d4 initial per slot above 4", False, "area_burst",
    ),
    "wall_of_fire": SpellSpec(
        "wall_of_fire", "Wall of Fire", 4, "evocation", 172, "Action", 120, "V, S, M", 0, False,
        True, 10, "DEX", "5d8", "fire", "+1d8 per slot above 4", False, "persistent_wall",
    ),
    # --- Level 5 (18) ---
    "greater_restoration": SpellSpec(
        "greater_restoration", "Greater Restoration", 5, "abjuration", 137, "Action", 5, "V, S, M", 100, True,
        False, 0, None, "", "", "", True, "single_restore",
    ),
    "mass_cure_wounds": SpellSpec(
        "mass_cure_wounds", "Mass Cure Wounds", 5, "abjuration", 147, "Action", 60, "V, S", 0, False,
        False, 0, None, "5d8+mod", "healing", "+1d8 per slot above 5", True, "area_heal",
    ),
    "wall_of_stone": SpellSpec(
        "wall_of_stone", "Wall of Stone", 5, "evocation", 173, "Action", 120, "V, S, M", 0, False,
        True, 100, "DEX", "", "", "", False, "persistent_wall",
    ),
    "cone_of_cold": SpellSpec(
        "cone_of_cold", "Cone of Cold", 5, "evocation", 117, "Action", 60, "V, S, M", 0, False,
        False, 0, "CON", "8d8", "cold", "+1d8 per slot above 5", False, "area_cone",
    ),
    "tree_stride": SpellSpec(
        "tree_stride", "Tree Stride", 5, "conjuration", 170, "Action", 0, "V, S", 0, False,
        True, 10, None, "", "", "", True, "self_buff_teleport",
    ),
    "insect_plague": SpellSpec(
        "insect_plague", "Insect Plague", 5, "conjuration", 143, "Action", 300, "V, S, M", 0, False,
        True, 100, "CON", "4d10", "piercing", "+1d10 per slot above 5", False, "persistent_area",
    ),
    "legend_lore": SpellSpec(
        "legend_lore", "Legend Lore", 5, "divination", 144, "10 minutes", 0, "V, S, M", 250, True,
        False, 0, None, "", "", "", True, "exploration_only",
    ),
    "summon_dragon": SpellSpec(
        "summon_dragon", "Summon Dragon", 5, "conjuration", 166, "Action", 60, "V, S, M", 500, False,
        True, 600, None, "1d6+4+lvl", "piercing", "AC 14+lvl, HP 50+10*(lvl-5), floor(lvl/2) Rend", False, "summon",
    ),
    "cloudkill": SpellSpec(
        "cloudkill", "Cloudkill", 5, "conjuration", 116, "Action", 120, "V, S", 0, False,
        True, 100, "CON", "5d8", "poison", "+1d8 per slot above 5", False, "persistent_area",
    ),
    "contagion": SpellSpec(
        "contagion", "Contagion", 5, "necromancy", 119, "Action", 5, "V, S", 0, False,
        False, 100800, "CON", "11d8", "necrotic", "", False, "single_save_control",
    ),
    "dominate_person": SpellSpec(
        "dominate_person", "Dominate Person", 5, "enchantment", 126, "Action", 60, "V, S", 0, False,
        True, 10, "WIS", "", "", "L6: 10m, L7: 1h, L8+: 8h", False, "single_save_control",
    ),
    "flame_strike": SpellSpec(
        "flame_strike", "Flame Strike", 5, "evocation", 132, "Action", 60, "V, S, M", 0, False,
        False, 0, "DEX", "5d6+5d6", "fire/radiant", "+1d6 fire and +1d6 radiant per slot above 5", False, "area_burst",
    ),
    "hold_monster": SpellSpec(
        "hold_monster", "Hold Monster", 5, "enchantment", 140, "Action", 90, "V, S, M", 0, False,
        True, 10, "WIS", "", "", "+1 creature per slot above 5", False, "single_save_control",
    ),
    "raise_dead": SpellSpec(
        "raise_dead", "Raise Dead", 5, "necromancy", 157, "1 hour", 5, "V, S, M", 500, True,
        False, 0, None, "", "", "", True, "exploration_only",
    ),
    "wall_of_force": SpellSpec(
        "wall_of_force", "Wall of Force", 5, "evocation", 172, "Action", 120, "V, S, M", 0, False,
        True, 100, None, "", "", "", False, "persistent_wall",
    ),
    "dispel_evil_and_good": SpellSpec(
        "dispel_evil_and_good", "Dispel Evil and Good", 5, "abjuration", 124, "Action", 0, "V, S, M", 0, False,
        True, 10, "CHA", "", "", "", False, "self_buff_followup",
    ),
    "animate_objects": SpellSpec(
        "animate_objects", "Animate Objects", 5, "transmutation", 108, "Action", 120, "V, S", 0, False,
        True, 10, None, "1d4+3", "force", "+1d4 (M) / +1d6 (L) / +1d12 (H) per slot above 5", False, "summon",
    ),
    "telekinesis": SpellSpec(
        "telekinesis", "Telekinesis", 5, "transmutation", 167, "Action", 60, "V, S", 0, False,
        True, 100, "STR", "", "", "", False, "single_save_control",
    ),
    # --- Level 6 (14) ---
    "blade_barrier": SpellSpec(
        "blade_barrier", "Blade Barrier", 6, "evocation", 113, "Action", 90, "V, S", 0, False,
        True, 100, "DEX", "6d10", "force", "", False, "persistent_wall",
    ),
    "chain_lightning": SpellSpec(
        "chain_lightning", "Chain Lightning", 6, "evocation", 114, "Action", 150, "V, S, M", 0, False,
        False, 0, "DEX", "10d8", "lightning", "+1 leap bolt per slot above 6", False, "chain_save",
    ),
    "circle_of_death": SpellSpec(
        "circle_of_death", "Circle of Death", 6, "necromancy", 115, "Action", 150, "V, S, M", 500, False,
        False, 0, "CON", "8d8", "necrotic", "+2d8 per slot above 6", False, "area_burst",
    ),
    "disintegrate": SpellSpec(
        "disintegrate", "Disintegrate", 6, "transmutation", 124, "Action", 60, "V, S, M", 0, False,
        False, 0, "DEX", "10d6+40", "force", "+3d6 per slot above 6", False, "single_save",
    ),
    "globe_of_invulnerability": SpellSpec(
        "globe_of_invulnerability", "Globe of Invulnerability", 6, "abjuration", 136, "Action", 0, "V, S, M", 0, False,
        True, 10, None, "", "", "Blocks +1 spell level per slot above 6", False, "emanation_buff",
    ),
    "harm": SpellSpec(
        "harm", "Harm", 6, "necromancy", 139, "Action", 60, "V, S", 0, False,
        False, 0, "CON", "14d6", "necrotic", "", False, "single_save",
    ),
    "heal": SpellSpec(
        "heal", "Heal", 6, "abjuration", 139, "Action", 60, "V, S", 0, False,
        False, 0, None, "70", "healing", "+10 HP per slot above 6", True, "single_heal",
    ),
    "heroes_feast": SpellSpec(
        "heroes_feast", "Heroes' Feast", 6, "conjuration", 140, "10 minutes", 0, "V, S, M", 1000, True,
        False, 14400, None, "2d10", "hp_max_bonus", "", True, "exploration_only",
    ),
    "irresistible_dance": SpellSpec(
        "irresistible_dance", "Irresistible Dance", 6, "enchantment", 143, "Action", 30, "V", 0, False,
        True, 10, "WIS", "", "", "", False, "single_save_control",
    ),
    "sunbeam": SpellSpec(
        "sunbeam", "Sunbeam", 6, "evocation", 166, "Action", 60, "V, S, M", 0, False,
        True, 10, "CON", "6d8", "radiant", "", False, "area_line_followup",
    ),
    "true_seeing": SpellSpec(
        "true_seeing", "True Seeing", 6, "divination", 171, "Action", 5, "V, S, M", 25, True,
        False, 600, None, "", "", "", True, "single_buff",
    ),
    "freezing_sphere": SpellSpec(
        "freezing_sphere", "Freezing Sphere", 6, "evocation", 134, "Action", 300, "V, S, M", 0, False,
        False, 0, "CON", "10d6", "cold", "+1d6 per slot above 6", False, "area_burst",
    ),
    "eyebite": SpellSpec(
        "eyebite", "Eyebite", 6, "necromancy", 129, "Action", 60, "V, S", 0, False,
        True, 10, "WIS", "", "", "", False, "single_save_control",
    ),
    "wall_of_thorns": SpellSpec(
        "wall_of_thorns", "Wall of Thorns", 6, "conjuration", 173, "Action", 120, "V, S, M", 0, False,
        True, 100, "DEX", "7d8", "piercing/slashing", "+1d8 per slot above 6", False, "persistent_wall",
    ),
}

# ---------------------------------------------------------------------------
# Rules constants (all verified from rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

EYEBITE_MODES: tuple[tuple[str, str], ...] = (
    ("asleep", "Asleep (Unconscious; wakes on damage)"),
    ("panicked", "Panicked (Frightened; flees away)"),
    ("sickened", "Sickened (Poisoned)"),
)

FIRE_SHIELD_MODES: tuple[tuple[str, str], ...] = (
    ("warm", "Warm Shield (Cold Resistance; melee attackers take 2d8 Fire)"),
    ("chill", "Chill Shield (Fire Resistance; melee attackers take 2d8 Cold)"),
)

DRACONIC_ELEMENTS: tuple[str, ...] = ("acid", "cold", "fire", "lightning", "poison")

ANIMATED_OBJECT_SIZES: dict[str, dict[str, Any]] = {
    # Animated Object stat block, p. 109, rules/SRD_CC_v5.2.pdf.
    "medium": {"label": "Medium", "cost": 1, "hp": 10, "size": "medium", "footprint": 1, "dice": 1, "die": 4, "flat": 3, "add_mod": False, "upcast_die": 4},
    "large": {"label": "Large", "cost": 2, "hp": 20, "size": "large", "footprint": 2, "dice": 2, "die": 6, "flat": 3, "add_mod": True, "upcast_die": 6},
    "huge": {"label": "Huge", "cost": 3, "hp": 40, "size": "huge", "footprint": 3, "dice": 2, "die": 12, "flat": 3, "add_mod": True, "upcast_die": 12},
}

CONTAGION_ABILITIES: tuple[str, ...] = ("STR", "DEX", "CON", "INT", "WIS", "CHA")

DISPEL_EVIL_GOOD_TYPES: frozenset[str] = frozenset({
    "celestial", "elemental", "fey", "fiend", "undead",
})

BANISHMENT_EXTRAPROPER_TYPES: frozenset[str] = frozenset({
    "aberration", "celestial", "elemental", "fey", "fiend",
})

# Bounded Beast profiles for Polymorph (p. 153–154) from Monsters → Animals (pp. 343–360), rules/SRD_CC_v5.2.pdf.
POLYMORPH_BEASTS: dict[str, dict[str, Any]] = {
    "frog": {
        "name": "Frog",
        "cr": 0,
        "size": "tiny",
        "ac": 11,
        "temp_hp": 1,
        "speed_feet": 20,
        "strength": 1, "dexterity": 13, "constitution": 8,
        "intelligence": 1, "wisdom": 8, "charisma": 3,
        "attack_name": "Hop", "attack_bonus": 1, "damage_dice": 0, "damage_die": 1, "damage_modifier": 0, "damage_type": "bludgeoning",
        "reach_feet": 5, "senses": ["darkvision_30"],
    },
    "goat": {
        "name": "Goat",
        "cr": 0,
        "size": "medium",
        "ac": 10,
        "temp_hp": 4,
        "speed_feet": 40,
        "strength": 11, "dexterity": 10, "constitution": 11,
        "intelligence": 2, "wisdom": 10, "charisma": 5,
        "attack_name": "Ram", "attack_bonus": 2, "damage_dice": 1, "damage_die": 4, "damage_modifier": 0, "damage_type": "bludgeoning",
        "reach_feet": 5, "senses": ["darkvision_60"],
    },
    "dire_wolf": {
        "name": "Dire Wolf",
        "cr": 1,
        "size": "large",
        "ac": 14,
        "temp_hp": 22,
        "speed_feet": 50,
        "strength": 17, "dexterity": 15, "constitution": 15,
        "intelligence": 3, "wisdom": 12, "charisma": 7,
        "attack_name": "Bite", "attack_bonus": 5, "damage_dice": 1, "damage_die": 10, "damage_modifier": 3, "damage_type": "piercing",
        "reach_feet": 5, "senses": ["darkvision_60"],
    },
    "brown_bear": {
        "name": "Brown Bear",
        "cr": 1,
        "size": "large",
        "ac": 11,
        "temp_hp": 22,
        "speed_feet": 40,
        "strength": 17, "dexterity": 12, "constitution": 15,
        "intelligence": 2, "wisdom": 13, "charisma": 7,
        "attack_name": "Bite", "attack_bonus": 5, "damage_dice": 1, "damage_die": 8, "damage_modifier": 3, "damage_type": "piercing",
        "reach_feet": 5, "senses": [],
    },
    "giant_ape": {
        "name": "Giant Ape",
        "cr": 7,
        "size": "huge",
        "ac": 12,
        "temp_hp": 168,
        "speed_feet": 40,
        "strength": 23, "dexterity": 14, "constitution": 18,
        "intelligence": 5, "wisdom": 12, "charisma": 7,
        "attack_name": "Fist", "attack_bonus": 9, "damage_dice": 3, "damage_die": 10, "damage_modifier": 6, "damage_type": "bludgeoning",
        "reach_feet": 10, "senses": [],
    },
    "tyrannosaurus_rex": {
        "name": "Tyrannosaurus Rex",
        "cr": 8,
        "size": "huge",
        "ac": 13,
        "temp_hp": 136,
        "speed_feet": 50,
        "strength": 25, "dexterity": 10, "constitution": 19,
        "intelligence": 2, "wisdom": 12, "charisma": 9,
        "attack_name": "Bite", "attack_bonus": 10, "damage_dice": 4, "damage_die": 12, "damage_modifier": 7, "damage_type": "piercing",
        "reach_feet": 10, "senses": [],
    },
}

# ---------------------------------------------------------------------------
# Pre- & post-merge spell slot access helpers (ranks 1..6)
# ---------------------------------------------------------------------------


def get_spell_slots(unit: Unit, rank: int) -> int:
    """Read slot count for rank 1..6; works before and after models.py adds spell_slots_4..6."""
    attr = f"spell_slots_{rank}"
    if hasattr(unit, attr):
        return int(getattr(unit, attr, 0) or 0)
    return int(unit.feature_uses.get(attr, 0) or 0)


def set_spell_slots(unit: Unit, rank: int, value: int) -> None:
    """Write slot count for rank 1..6; falls back to feature_uses until models.py adds fields."""
    clamped = max(0, int(value))
    attr = f"spell_slots_{rank}"
    if hasattr(unit, attr):
        setattr(unit, attr, clamped)
    else:
        unit.feature_uses[attr] = clamped


def available_l4_l6_ranks(unit: Unit, min_rank: int) -> list[int]:
    """Return sorted available spell slot ranks in [min_rank..6]."""
    return [r for r in range(max(1, min_rank), 7) if get_spell_slots(unit, r) > 0]


def has_l4_l6_slot(unit: Unit, min_rank: int) -> bool:
    return bool(available_l4_l6_ranks(unit, min_rank))


def spend_l4_l6_slot(unit: Unit, min_rank: int, *, requested_rank: int | None = None) -> int:
    """Spend the requested (or lowest available) slot >= min_rank and return the rank spent."""
    ranks = available_l4_l6_ranks(unit, min_rank)
    if requested_rank is not None:
        if requested_rank < min_rank:
            raise ValueError(f"That spell requires at least a level {min_rank} spell slot.")
        if requested_rank not in ranks:
            raise ValueError(f"No level {requested_rank} spell slot remaining.")
        chosen = requested_rank
    else:
        if not ranks:
            raise ValueError(f"Need a level {min_rank}+ spell slot.")
        chosen = ranks[0]
    set_spell_slots(unit, chosen, get_spell_slots(unit, chosen) - 1)
    return chosen


# ---------------------------------------------------------------------------
# Geometry helpers (world XZ grid, 1 square = 5 ft)
# ---------------------------------------------------------------------------


def cone_cells(
    origin: tuple[int, int],
    toward: tuple[int, int],
    length_squares: int,
    grid,
) -> list[tuple[int, int]]:
    """5E Cone (width at distance d equals d): cells inside a 90-degree cone (half-angle ~26.6 deg)."""
    ox, oy = origin
    tx, ty = toward
    dx = tx - ox
    dy = ty - oy
    if dx == 0 and dy == 0:
        return []
    axis_len = math.hypot(dx, dy)
    ux, uy = dx / axis_len, dy / axis_len
    # Standard 5e cone width = distance -> half-width = d/2 -> tan(theta) = 0.5 -> cos(theta) = 2/sqrt(5) ~ 0.8944
    # Using cos >= 0.707 (45 deg half-angle) gives the classic tactical 90-deg cone while still
    # remaining faithful on discrete grids. Use exact half-width <= d/2 + 0.5 for clean 5e cone width=length.
    cells: list[tuple[int, int]] = []
    for x in range(max(0, ox - length_squares), min(grid.width, ox + length_squares + 1)):
        for y in range(max(0, oy - length_squares), min(grid.height, oy + length_squares + 1)):
            if (x, y) == origin:
                continue
            rx, ry = x - ox, y - oy
            if max(abs(rx), abs(ry)) > length_squares:
                continue
            proj = rx * ux + ry * uy
            if proj <= 0 or proj > length_squares + 0.5:
                continue
            perp = abs(-uy * rx + ux * ry)
            if perp <= (proj * 0.5) + 0.5:
                cells.append((x, y))
    return cells


def wall_line_cells(
    anchor: tuple[int, int],
    length_squares: int,
    orientation: str,
    grid,
) -> list[tuple[int, int]]:
    """Straight horizontal ('ew') or vertical ('ns') wall centered on `anchor`."""
    ax, ay = anchor
    half = length_squares // 2
    cells: list[tuple[int, int]] = []
    if orientation == "ns":
        for dy in range(-half, length_squares - half):
            ny = ay + dy
            if 0 <= ax < grid.width and 0 <= ny < grid.height:
                cells.append((ax, ny))
    else:
        for dx in range(-half, length_squares - half):
            nx = ax + dx
            if 0 <= nx < grid.width and 0 <= ay < grid.height:
                cells.append((nx, ay))
    return cells


def wall_ring_cells(center: tuple[int, int], radius_squares: int, grid) -> list[tuple[int, int]]:
    """Hollow ring of perimeter squares at Chebyshev distance == radius_squares."""
    cx, cy = center
    cells: list[tuple[int, int]] = []
    for x in range(max(0, cx - radius_squares), min(grid.width, cx + radius_squares + 1)):
        for y in range(max(0, cy - radius_squares), min(grid.height, cy + radius_squares + 1)):
            if max(abs(x - cx), abs(y - cy)) == radius_squares:
                cells.append((x, y))
    return cells


def hot_side_cells(
    wall_tiles: list[tuple[int, int]],
    side: str,
    reach_squares: int,
    grid,
) -> list[tuple[int, int]]:
    """Wall of Fire p. 172: tiles within 10 ft (2 squares) of the chosen hot side (plus wall tiles)."""
    wall_set = set(wall_tiles)
    result = set(wall_tiles)
    deltas = {
        "north": (0, -1),
        "south": (0, 1),
        "east": (1, 0),
        "west": (-1, 0),
    }
    if side in deltas:
        dx, dy = deltas[side]
        for wx, wy in wall_tiles:
            for step in range(1, reach_squares + 1):
                nx, ny = wx + dx * step, wy + dy * step
                if 0 <= nx < grid.width and 0 <= ny < grid.height:
                    result.add((nx, ny))
    elif side == "inside" and wall_tiles:
        xs = [x for x, _ in wall_tiles]
        ys = [y for _, y in wall_tiles]
        cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
        for x in range(min(xs), max(xs) + 1):
            for y in range(min(ys), max(ys) + 1):
                if (x, y) in wall_set:
                    continue
                if min(max(abs(x - wx), abs(y - wy)) for wx, wy in wall_tiles) <= reach_squares:
                    if abs(x - cx) < (max(xs) - min(xs)) / 2.0 and abs(y - cy) < (max(ys) - min(ys)) / 2.0:
                        result.add((x, y))
    else:
        for wx, wy in wall_tiles:
            for ox in range(-reach_squares, reach_squares + 1):
                for oy in range(-reach_squares, reach_squares + 1):
                    nx, ny = wx + ox, wy + oy
                    if 0 <= nx < grid.width and 0 <= ny < grid.height:
                        result.add((nx, ny))
    return sorted(result)


def spawn_tiles_for_footprint(
    caster: Unit,
    grid,
    occupied: set[tuple[int, int]],
    void_tiles: set[tuple[int, int]],
    *,
    footprint: int,
    range_squares: int,
) -> list[tuple[int, int]]:
    """Valid unoccupied top-left origins within `range_squares` of `caster` for a square footprint."""
    c_cells = caster.occupied_cells()
    valid: list[tuple[int, int]] = []
    for x in range(0, max(0, grid.width - footprint + 1)):
        for y in range(0, max(0, grid.height - footprint + 1)):
            fp = [(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)]
            if any(
                (cx, cy) in occupied
                or (cx, cy) in void_tiles
                or not grid.is_walkable(cx, cy)
                for cx, cy in fp
            ):
                continue
            dist = min(
                max(abs(cx - ux), abs(cy - uy))
                for cx, cy in fp
                for ux, uy in c_cells
            )
            if dist <= range_squares:
                valid.append((x, y))
    return valid


# ---------------------------------------------------------------------------
# Summon Unit Factories (exact SRD 5.2 stat blocks)
# ---------------------------------------------------------------------------


def make_draconic_spirit_unit(
    caster: Unit,
    origin: tuple[int, int],
    *,
    shared_element: str = "fire",
    slot_level: int = 5,
) -> Unit:
    """Draconic Spirit stat block (Summon Dragon p. 166, rules/SRD_CC_v5.2.pdf)."""
    from srd.abilities import spellcasting_modifier, unit_spell_save_dc
    rank = max(5, int(slot_level))
    elem = shared_element if shared_element in DRACONIC_ELEMENTS else "fire"
    hp_max = 50 + 10 * (rank - 5)
    ac = 14 + rank
    spell_atk = caster.proficiency_bonus + spellcasting_modifier(caster)
    spell_dc = unit_spell_save_dc(caster, "summon_dragon")
    rend_count = max(2, rank // 2)
    unit = Unit(
        id=f"draconic_spirit_{caster.id}",
        name="Draconic Spirit",
        kind="draconic_spirit",
        controller=caster.controller,
        position=Vec3(x=origin[0], y=origin[1], z=0),
        facing=caster.facing,
        size="large",
        footprint_w=2,
        footprint_h=2,
        creature_type="dragon",
        class_kit="summon",
        class_level=rank,
        proficiency_bonus=caster.proficiency_bonus,
        hp=hp_max,
        hp_max=hp_max,
        armor_class=ac,
        speed_feet=60,
        movement_max=12.0,
        movement_remaining=12.0,
        strength=19,
        dexterity=14,
        constitution=17,
        intelligence=10,
        wisdom=14,
        charisma=14,
        attack_name="Rend",
        attack_kind="melee",
        attack_bonus=spell_atk,
        melee_attack=spell_atk,
        damage_dice=1,
        damage_die=6,
        damage_modifier=4 + rank,
        damage_type="piercing",
        range_feet=10,
        damage_resistances=list(DRACONIC_ELEMENTS),
        condition_immunities=["charmed", "frightened", "poisoned"],
        senses=["blindsight_30", "darkvision_60"],
        granted_abilities=["dragon_rend", "dragon_breath"],
    )
    unit.summon_owner_id = caster.id
    unit.summon_kind = "draconic_spirit"
    unit.spell_modifiers["dragon_meta"] = {
        "slot_level": rank,
        "element": elem,
        "owner_spell_dc": spell_dc,
        "owner_spell_atk": spell_atk,
        "rend_attacks": rend_count,
    }
    return unit


def make_animated_object_unit(
    caster: Unit,
    origin: tuple[int, int],
    *,
    size_choice: str = "medium",
    slot_level: int = 5,
    index: int = 1,
) -> Unit:
    """Animated Object stat block (Animate Objects pp. 108–109, rules/SRD_CC_v5.2.pdf)."""
    from srd.abilities import spellcasting_modifier
    rank = max(5, int(slot_level))
    spec = ANIMATED_OBJECT_SIZES.get(size_choice, ANIMATED_OBJECT_SIZES["medium"])
    spell_mod = spellcasting_modifier(caster)
    spell_atk = caster.proficiency_bonus + spell_mod
    upcast = max(0, rank - 5)
    dice_count = int(spec["dice"]) + upcast
    die_sides = int(spec["die"])
    dmg_mod = int(spec["flat"]) + (spell_mod if spec["add_mod"] else 0)
    fp = int(spec["footprint"])
    hp_max = int(spec["hp"])
    unit = Unit(
        id=f"animated_object_{caster.id}_{index}",
        name=f"Animated Object ({spec['label']})",
        kind="spiritual_weapon",
        controller=caster.controller,
        position=Vec3(x=origin[0], y=origin[1], z=0),
        facing=caster.facing,
        size=spec["size"],
        footprint_w=fp,
        footprint_h=fp,
        creature_type="construct",
        class_kit="summon",
        class_level=rank,
        proficiency_bonus=caster.proficiency_bonus,
        hp=hp_max,
        hp_max=hp_max,
        armor_class=15,
        speed_feet=30,
        movement_max=6.0,
        movement_remaining=6.0,
        strength=16,
        dexterity=10,
        constitution=10,
        intelligence=3,
        wisdom=3,
        charisma=1,
        attack_name="Slam",
        attack_kind="melee",
        attack_bonus=spell_atk,
        melee_attack=spell_atk,
        damage_dice=dice_count,
        damage_die=die_sides,
        damage_modifier=dmg_mod,
        damage_type="force",
        range_feet=5,
        damage_immunities=["poison", "psychic"],
        condition_immunities=["charmed", "exhaustion", "frightened", "paralyzed", "poisoned"],
        senses=["blindsight_30"],
        granted_abilities=["animated_object_slam"],
    )
    unit.summon_owner_id = caster.id
    unit.summon_kind = "animated_object"
    unit.spell_modifiers["animated_meta"] = {
        "size_choice": size_choice,
        "slot_level": rank,
        "commanded": True,
    }
    return unit


# ---------------------------------------------------------------------------
# AbilityDef registration for all 52 C5 spells + follow-up actions
# ---------------------------------------------------------------------------


def install_c5_l4_l6_abilities(abilities: dict[str, Any], definition: Any = None) -> None:
    """Register all 52 C5 Level 4–6 SRD 5.2 spells and their combat follow-up actions."""
    if definition is None:
        from srd.abilities import AbilityDef
        definition = AbilityDef
    # =======================================================================
    # LEVEL 4 SPELLS (20)
    # =======================================================================
    abilities["aura_of_life"] = definition(
        id="aura_of_life",
        label="Aura of Life",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="aura_of_life",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 10 min. 30-ft Emanation: you and allies gain Necrotic Resistance, Hit Point maximums can't be reduced, and 0-HP allies starting a turn inside regain 1 HP.",
    )
    abilities["death_ward"] = definition(
        id="death_ward",
        label="Death Ward",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=4800,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="death_ward",
        delivery="buff",
        requires_los=False,
        description="Action. Touch, 8 hours. The first time the target would drop to 0 HP, it drops to 1 HP instead (or negates one instant-death effect), and the ward ends.",
    )
    abilities["blight"] = definition(
        id="blight",
        label="Blight",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="blight",
        delivery="column",
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
        description="Action. 30 ft. Constitution save: 8d8 Necrotic damage, half on success. Plant creatures automatically fail. (+1d8 per slot above 4.)",
    )
    abilities["ice_storm"] = definition(
        id="ice_storm",
        label="Ice Storm",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=1,
        range_feet=300,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="ice_storm",
        delivery="column",
        save_ability="DEX",
        requires_los=False,
        description="Action. 20-ft-radius Cylinder within 300 ft. Dexterity save: 2d10 Bludgeoning + 4d6 Cold damage, half on success. Ground becomes Difficult Terrain until end of your next turn.",
    )
    abilities["freedom_of_movement"] = definition(
        id="freedom_of_movement",
        label="Freedom of Movement",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="freedom_of_movement",
        delivery="buff",
        requires_los=False,
        description="Action. Touch, 1 hour. Target ignores Difficult Terrain, resists magical Speed reduction, Paralyzed, and Restrained, gains a Swim Speed, and can spend 5 ft of movement to escape nonmagical grapples.",
    )
    abilities["polymorph"] = definition(
        id="polymorph",
        label="Polymorph",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=600,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="polymorph",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Concentration, 1 hr. Unwilling target makes a Wisdom save or transforms into a Beast of CR <= its level/CR, gaining the Beast's HP as Temporary Hit Points.",
    )
    abilities["arcane_eye"] = definition(
        id="arcane_eye",
        label="Arcane Eye",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=600,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="arcane_eye",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 hr. Creates an invisible, invulnerable scouting eye with 30-ft Darkvision that reveals hidden foes and scouts ahead during exploration.",
    )
    abilities["charm_monster"] = definition(
        id="charm_monster",
        label="Charm Monster",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=600,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="charm_monster",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 30 ft, 1 hr. Target makes a Wisdom save (with Advantage in combat) or is Charmed and Friendly until the spell ends or you or your allies damage it.",
    )
    abilities["banishment"] = definition(
        id="banishment",
        label="Banishment",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="banishment",
        delivery="buff",
        save_ability="CHA",
        requires_los=True,
        requires_seen=True,
        description="Action. 30 ft. Concentration, 1 min. Charisma save or target is banished off the battlefield and Incapacitated until Concentration ends (extraplanar foes stay banished after 1 min).",
    )
    abilities["black_tentacles"] = definition(
        id="black_tentacles",
        label="Black Tentacles",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=90,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="black_tentacles",
        delivery="buff",
        save_ability="STR",
        requires_los=False,
        description="Action. Concentration, 1 min. 20-ft square within 90 ft becomes Difficult Terrain. Strength save on cast, entry, or turn end: 3d6 Bludgeoning and Restrained.",
    )
    abilities["black_tentacles_escape"] = definition(
        id="black_tentacles_escape",
        label="Break Free (Tentacles)",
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
        icon="black_tentacles",
        delivery="buff",
        requires_los=False,
        description="Action. Make a Strength (Athletics) check against the caster's spell save DC to escape Black Tentacles.",
    )
    abilities["confusion"] = definition(
        id="confusion",
        label="Confusion",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=90,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="confusion",
        delivery="buff",
        save_ability="WIS",
        requires_los=False,
        description="Action. Concentration, 1 min. 10-ft-radius Sphere within 90 ft (+5 ft/slot). Wisdom save or target loses Bonus Actions/Reactions and rolls d10 each turn for behavior; repeats save at turn end.",
    )
    abilities["dimension_door"] = definition(
        id="dimension_door",
        label="Dimension Door",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=500,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="dimension_door",
        delivery="buff",
        requires_los=False,
        description="Action. Teleport yourself (and optionally one willing adjacent ally) to any unoccupied space within 500 feet.",
    )
    abilities["fire_shield"] = definition(
        id="fire_shield",
        label="Fire Shield",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="fire_shield",
        delivery="buff",
        requires_los=False,
        description="Action. 10 min (no Concentration). Choose Warm (Cold Resistance, melee hits deal 2d8 Fire backlash) or Chill (Fire Resistance, melee hits deal 2d8 Cold backlash).",
    )
    abilities["greater_invisibility"] = definition(
        id="greater_invisibility",
        label="Greater Invisibility",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="greater_invisibility",
        delivery="buff",
        requires_los=False,
        description="Action. Touch. Concentration, 1 min. Target gains the Invisible condition and stays invisible even when attacking or casting spells.",
    )
    abilities["guardian_of_faith"] = definition(
        id="guardian_of_faith",
        label="Guardian of Faith",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=4800,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="guardian_of_faith",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. 30 ft, 8 hours (no Concentration). Conjures an invulnerable Large spectral guardian: enemies entering within 10 ft or starting a turn there make a Dexterity save for 20 Radiant (half on pass); vanishes after 60 total damage.",
    )
    abilities["phantasmal_killer"] = definition(
        id="phantasmal_killer",
        label="Phantasmal Killer",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="phantasmal_killer",
        delivery="column",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 120 ft. Concentration, 1 min. Wisdom save: 4d10 Psychic (+1d10/slot) and Disadvantage on attacks and checks (half damage and ends on pass). Repeats save at turn end for 4d10 Psychic.",
    )
    abilities["resilient_sphere"] = definition(
        id="resilient_sphere",
        label="Resilient Sphere",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="resilient_sphere",
        delivery="buff",
        save_ability="DEX",
        requires_los=True,
        description="Action. 30 ft. Concentration, 1 min. Encloses a Large or smaller creature (Dexterity save if unwilling) in an impervious barrier; nothing passes through and Speed is halved while rolling it.",
    )
    abilities["stoneskin"] = definition(
        id="stoneskin",
        label="Stoneskin",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="stoneskin",
        delivery="buff",
        requires_los=False,
        description="Action. Touch. Concentration, 1 hr (100+ GP diamond dust). Grants Resistance to Bludgeoning, Piercing, and Slashing damage.",
    )
    abilities["vitriolic_sphere"] = definition(
        id="vitriolic_sphere",
        label="Vitriolic Sphere",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=150,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="vitriolic_sphere",
        delivery="projectile",
        save_ability="DEX",
        requires_los=False,
        description="Action. 20-ft-radius Sphere within 150 ft. Dexterity save: 10d4 Acid (+2d4/slot) plus 5d4 Acid at end of next turn on fail; half initial damage only on pass.",
    )
    abilities["wall_of_fire"] = definition(
        id="wall_of_fire",
        label="Wall of Fire",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="wall_of_fire",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. Concentration, 1 min. Opaque 60-ft line or 20-ft ring within 120 ft. 5d8 Fire (+1d8/slot) DEX save half on cast; chosen hot side (10 ft) and wall deal 5d8 Fire on entry or turn end.",
    )

    # =======================================================================
    # LEVEL 5 SPELLS (18)
    # =======================================================================
    abilities["greater_restoration"] = definition(
        id="greater_restoration",
        label="Greater Restoration",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon="greater_restoration",
        delivery="heal",
        requires_los=False,
        description="Action. Touch (100+ GP diamond dust). Ends 1 Exhaustion level, Charmed/Petrified, a curse, an ability score reduction, or a Hit Point maximum reduction.",
    )
    abilities["mass_cure_wounds"] = definition(
        id="mass_cure_wounds",
        label="Mass Cure Wounds",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="mass_cure_wounds",
        delivery="heal",
        requires_los=False,
        description="Action. 30-ft-radius Sphere within 60 ft. Up to 6 allies regain 5d8 + spellcasting modifier Hit Points (+1d8 per slot above 5).",
    )
    abilities["wall_of_stone"] = definition(
        id="wall_of_stone",
        label="Wall of Stone",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="wall_of_stone",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. Concentration, 10 min. Raises opaque solid stone barrier panels (AC 15, 180 HP/panel) within 120 ft, pushing overlapping creatures aside.",
    )
    abilities["cone_of_cold"] = definition(
        id="cone_of_cold",
        label="Cone of Cold",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="cone_of_cold",
        delivery="column",
        save_ability="CON",
        requires_los=False,
        description="Action. 60-ft Cone from you. Constitution save: 8d8 Cold damage (+1d8/slot), half on success.",
    )
    abilities["tree_stride"] = definition(
        id="tree_stride",
        label="Tree Stride",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="tree_stride",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 min. Once per turn, spend 10 ft of movement to step into an adjacent living tree and emerge beside another tree within 500 ft.",
    )
    abilities["tree_stride_step"] = definition(
        id="tree_stride_step",
        label="Tree Stride Step",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=500,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="tree_stride",
        delivery="buff",
        requires_los=False,
        description="Once per turn while concentrating on Tree Stride: spend 10 ft of movement beside a tree to emerge adjacent to another living tree.",
    )
    abilities["insect_plague"] = definition(
        id="insect_plague",
        label="Insect Plague",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=100,
        range_feet=300,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="insect_plague",
        delivery="buff",
        save_ability="CON",
        requires_los=False,
        description="Action. Concentration, 10 min. 20-ft-radius Sphere within 300 ft (Lightly Obscured, Difficult Terrain). Constitution save on cast, entry, or turn end: 4d10 Piercing (+1d10/slot), half on pass.",
    )
    abilities["legend_lore"] = definition(
        id="legend_lore",
        label="Legend Lore",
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
        icon="legend_lore",
        delivery="buff",
        requires_los=False,
        disabled_reason="Legend Lore requires a 10-minute casting time during exploration.",
        description="10 minutes (250+ GP incense). Exploration divination revealing significant lore about a famous person, place, or object.",
    )
    abilities["summon_dragon"] = definition(
        id="summon_dragon",
        label="Summon Dragon",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=600,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="summon_dragon",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 hr (500+ GP dragon focus). Summons a Large Draconic Spirit ally (Shared Resistance, Rend multiattack, and 30-ft Cone Breath Weapon).",
    )
    abilities["dragon_rend"] = definition(
        id="dragon_rend",
        label="Draconic Rend",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="summon_dragon",
        delivery="melee",
        requires_los=True,
        description="Action. Draconic Spirit makes floor(spell level / 2) Rend attacks (10-ft reach, 1d6 + 4 + spell level Piercing).",
    )
    abilities["dragon_breath"] = definition(
        id="dragon_breath",
        label="Draconic Breath Weapon",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="summon_dragon",
        delivery="column",
        save_ability="DEX",
        requires_los=False,
        description="Action. 30-ft Cone. Dexterity save vs owner's spell DC: 2d6 elemental damage, half on success.",
    )
    abilities["cloudkill"] = definition(
        id="cloudkill",
        label="Cloudkill",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="cloudkill",
        delivery="buff",
        save_ability="CON",
        requires_los=False,
        description="Action. Concentration, 10 min. 20-ft-radius Heavily Obscured fog within 120 ft; drifts 10 ft away from you each turn. Constitution save: 5d8 Poison (+1d8/slot), half on pass.",
    )
    abilities["contagion"] = definition(
        id="contagion",
        label="Contagion",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=100800,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="contagion",
        delivery="melee",
        save_ability="CON",
        requires_los=False,
        description="Action. Touch. Constitution save or target takes 11d8 Necrotic damage, is Poisoned, and has Disadvantage on saves with a chosen ability until 3 successes (or 7 days after 3 failures).",
    )
    abilities["dominate_person"] = definition(
        id="dominate_person",
        label="Dominate Person",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="dominate_person",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Concentration, 1 min (10 min at L6). Humanoid makes a Wisdom save (Advantage in combat) or is Charmed and fights for you; repeats save when damaged.",
    )
    abilities["flame_strike"] = definition(
        id="flame_strike",
        label="Flame Strike",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="flame_strike",
        delivery="column",
        save_ability="DEX",
        requires_los=False,
        description="Action. 10-ft-radius Cylinder within 60 ft. Dexterity save: 5d6 Fire + 5d6 Radiant (+1d6 each per slot above 5), half on success.",
    )
    abilities["hold_monster"] = definition(
        id="hold_monster",
        label="Hold Monster",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=10,
        range_feet=90,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="hold_monster",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 90 ft. Concentration, 1 min. Any creature makes a Wisdom save or is Paralyzed; repeats save at end of each turn. (+1 target per slot above 5.)",
    )
    abilities["raise_dead"] = definition(
        id="raise_dead",
        label="Raise Dead",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally",
        multi_confirm=False,
        icon="raise_dead",
        delivery="heal",
        requires_los=False,
        disabled_reason="Raise Dead requires a 1-hour casting time outside combat.",
        description="1 hour (500+ GP diamond). Exploration ritual returning a creature dead <= 10 days to life with 1 HP and a -4 D20 Test penalty that recovers by 1 per Long Rest.",
    )
    abilities["wall_of_force"] = definition(
        id="wall_of_force",
        label="Wall of Force",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="wall_of_force",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 10 min. Creates an invisible, impervious, impassable wall of magical force within 120 ft (immune to damage and Dispel Magic; destroyed by Disintegrate).",
    )
    abilities["dispel_evil_and_good"] = definition(
        id="dispel_evil_and_good",
        label="Dispel Evil and Good",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="dispel_evil_and_good",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 min. Celestials, Elementals, Fey, Fiends, and Undead have Disadvantage on attacks against you. End early with Break Enchantment or Dismissal.",
    )
    abilities["dispel_break_enchantment"] = definition(
        id="dispel_break_enchantment",
        label="Break Enchantment",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="dispel_evil_and_good",
        delivery="buff",
        requires_los=False,
        description="Action. End Dispel Evil and Good to free a touched creature from Charmed, Frightened, or possession by a Celestial, Elemental, Fey, Fiend, or Undead.",
    )
    abilities["dispel_dismissal"] = definition(
        id="dispel_dismissal",
        label="Dismissal",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="dispel_evil_and_good",
        delivery="buff",
        save_ability="CHA",
        requires_los=True,
        requires_seen=True,
        description="Action. End Dispel Evil and Good: an adjacent Celestial, Elemental, Fey, Fiend, or Undead makes a Charisma save or is banished to its home plane.",
    )
    abilities["animate_objects"] = definition(
        id="animate_objects",
        label="Animate Objects",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="animate_objects",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 min. Animates up to your spellcasting modifier in Medium (1), Large (2), or Huge (3) Construct allies; Bonus Action commands them to strike.",
    )
    abilities["command_animated_object"] = definition(
        id="command_animated_object",
        label="Command Animated Objects",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=500,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="animate_objects",
        delivery="buff",
        requires_los=False,
        description="Bonus Action. Mentally command your Animated Objects to attack a chosen enemy.",
    )
    abilities["animated_object_slam"] = definition(
        id="animated_object_slam",
        label="Object Slam",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="animate_objects",
        delivery="melee",
        requires_los=True,
        description="Action. Animated Object makes a Force Slam melee attack using its creator's spell attack modifier.",
    )
    abilities["telekinesis"] = definition(
        id="telekinesis",
        label="Telekinesis",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=100,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="telekinesis",
        delivery="buff",
        save_ability="STR",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Concentration, 10 min. Huge or smaller target makes a Strength save or is Restrained until end of your next turn and moved up to 30 ft; repeatable as a Magic action.",
    )
    abilities["telekinesis_exert"] = definition(
        id="telekinesis_exert",
        label="Telekinetic Grip",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="telekinesis",
        delivery="buff",
        save_ability="STR",
        requires_los=True,
        requires_seen=True,
        description="Action. Maintain or shift Telekinesis onto a Huge or smaller creature within 60 ft (STR save or Restrained and moved up to 30 ft).",
    )

    # =======================================================================
    # LEVEL 6 SPELLS (12)
    # =======================================================================
    abilities["blade_barrier"] = definition(
        id="blade_barrier",
        label="Blade Barrier",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=100,
        range_feet=90,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="blade_barrier",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. Concentration, 10 min. Wall of whirling magical blades (Difficult Terrain, Three-Quarters Cover). Dexterity save on cast, entry, or turn end: 6d10 Force, half on pass.",
    )
    abilities["chain_lightning"] = definition(
        id="chain_lightning",
        label="Chain Lightning",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=150,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="chain_lightning",
        delivery="projectile",
        save_ability="DEX",
        requires_los=True,
        requires_seen=True,
        description="Action. 150 ft. Strikes primary target and leaps to up to 3 additional targets within 30 ft (+1/slot). Each makes a Dexterity save: 10d8 Lightning, half on success.",
    )
    abilities["circle_of_death"] = definition(
        id="circle_of_death",
        label="Circle of Death",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=150,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="circle_of_death",
        delivery="column",
        save_ability="CON",
        requires_los=False,
        description="Action. 60-ft-radius Sphere within 150 ft (500+ GP black pearl powder). Constitution save: 8d8 Necrotic (+2d8/slot), half on success.",
    )
    abilities["disintegrate"] = definition(
        id="disintegrate",
        label="Disintegrate",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="disintegrate",
        delivery="projectile",
        save_ability="DEX",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Dexterity save: 10d6 + 40 Force (+3d6/slot) on fail (0 on pass); 0 HP turns target to dust. Automatically destroys Wall of Force or Resilient Sphere.",
    )
    abilities["globe_of_invulnerability"] = definition(
        id="globe_of_invulnerability",
        label="Globe of Invulnerability",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="globe_of_invulnerability",
        delivery="buff",
        requires_los=False,
        description="Action. Concentration, 1 min. Immobile 10-ft Emanation around you: spells of level 5 or lower (+1/slot) cast from outside cannot affect anything inside.",
    )
    abilities["harm"] = definition(
        id="harm",
        label="Harm",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="harm",
        delivery="column",
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Constitution save: 14d6 Necrotic (half on pass). On fail, reduces target's Hit Point maximum by Necrotic damage taken (not below 1).",
    )
    abilities["heal"] = definition(
        id="heal",
        label="Heal",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="heal",
        delivery="heal",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Restores 70 Hit Points (+10/slot) and ends the Blinded, Deafened, and Poisoned conditions.",
    )
    abilities["heroes_feast"] = definition(
        id="heroes_feast",
        label="Heroes' Feast",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=14400,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="heroes_feast",
        delivery="buff",
        requires_los=False,
        disabled_reason="Heroes' Feast requires a 10-minute casting time and 1 hour to dine during exploration.",
        description="10 min + 1 hr dining (1,000+ GP bowl). For 24 hours, up to 12 partakers gain Poison Resistance, Immunity to Frightened and Poisoned, and +2d10 HP maximum and current HP.",
    )
    abilities["irresistible_dance"] = definition(
        id="irresistible_dance",
        label="Irresistible Dance",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="irresistible_dance",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 30 ft. Concentration, 1 min. Wisdom save: on pass, dances in place until end of next turn; on fail, Charmed, Speed 0, Disadvantage on DEX saves and attacks, Advantage on attacks against it.",
    )
    abilities["irresistible_dance_collect"] = definition(
        id="irresistible_dance_collect",
        label="Collect Yourself (Dance)",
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
        icon="irresistible_dance",
        delivery="buff",
        requires_los=False,
        description="Action. Repeat the Wisdom saving throw against Irresistible Dance, ending the spell on a success.",
    )
    abilities["sunbeam"] = definition(
        id="sunbeam",
        label="Sunbeam",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="sunbeam",
        delivery="column",
        save_ability="CON",
        requires_los=False,
        description="Action. Concentration, 1 min. 60-ft x 5-ft Line of sunlight. Constitution save: 6d8 Radiant and Blinded until start of your next turn (half damage only on pass). Repeatable as a Magic action.",
    )
    abilities["sunbeam_bolt"] = definition(
        id="sunbeam_bolt",
        label="Sunbeam Ray",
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
        icon="sunbeam",
        delivery="column",
        save_ability="CON",
        requires_los=False,
        description="Action. While concentrating on Sunbeam, launch a new 60-ft x 5-ft Line of sunlight (6d8 Radiant + Blinded, CON save half).",
    )
    abilities["true_seeing"] = definition(
        id="true_seeing",
        label="True Seeing",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=600,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="true_seeing",
        delivery="buff",
        requires_los=False,
        description="Action. Touch, 1 hr (25+ GP mushroom powder). Grants 120-ft Truesight.",
    )
    abilities["freezing_sphere"] = definition(
        id="freezing_sphere",
        label="Freezing Sphere",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=300,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="freezing_sphere",
        delivery="projectile",
        save_ability="CON",
        requires_los=False,
        description="Action. 60-ft-radius Sphere within 300 ft. Constitution save: 10d6 Cold (+1d6/slot), half on success. Freezes water 30 ft square, restraining swimming creatures.",
    )
    abilities["freezing_sphere_hurl"] = definition(
        id="freezing_sphere_hurl",
        label="Hurl Freezing Globe",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=40,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="freezing_sphere",
        delivery="projectile",
        save_ability="CON",
        requires_los=False,
        description="Action. Throw a held Freezing Sphere globe up to 40 feet, detonating in a 60-ft-radius Sphere (10d6 Cold, CON save half).",
    )
    abilities["eyebite"] = definition(
        id="eyebite",
        label="Eyebite",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="eyebite",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. 60 ft. Concentration, 1 min. Wisdom save or suffer Asleep (Unconscious), Panicked (Frightened), or Sickened (Poisoned). Repeatable as a Magic action on each turn.",
    )
    abilities["eyebite_gaze"] = definition(
        id="eyebite_gaze",
        label="Eyebite Gaze",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="eyebite",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description="Action. While concentrating on Eyebite, gaze at another creature within 60 feet (WIS save or Asleep, Panicked, or Sickened).",
    )
    abilities["wall_of_thorns"] = definition(
        id="wall_of_thorns",
        label="Wall of Thorns",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=100,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="wall_of_thorns",
        delivery="buff",
        save_ability="DEX",
        requires_los=False,
        description="Action. Concentration, 10 min. Opaque 60-ft line or 20-ft ring of razor brush (4x movement cost). Dexterity save: 7d8 Piercing (+1d8/slot) on cast; 7d8 Slashing on entry or turn end, half on pass.",
    )
    from srd.spells_l4_l6 import install_all_abilities

    install_all_abilities(abilities, definition)


def _merge_discovered_l4_l6_spells() -> None:
    """Merge auto-discovered per-spell modules from `srd/spells_l4_l6/`."""
    global L4_SPELLS, L5_SPELLS, L6_SPELLS, L4_L6_SPELLS, L4_L6_ICON_IDS
    global L4_L6_FOLLOWUPS, L4_L6_AREAS, L4_L6_EXPLORATION_SPELLS
    from srd.spells_l4_l6 import (
        collect_class_list_entries,
        collect_icon_ids,
        collect_id_set,
        collect_specs,
    )

    specs = collect_specs()
    if specs:
        L4_L6_SPELL_SPECS.update(specs)
        L4_SPELLS = tuple(dict.fromkeys((*L4_SPELLS, *(sid for sid, sp in specs.items() if sp.level == 4))))
        L5_SPELLS = tuple(dict.fromkeys((*L5_SPELLS, *(sid for sid, sp in specs.items() if sp.level == 5))))
        L6_SPELLS = tuple(dict.fromkeys((*L6_SPELLS, *(sid for sid, sp in specs.items() if sp.level == 6))))
        L4_L6_SPELLS = frozenset(L4_SPELLS + L5_SPELLS + L6_SPELLS)
    entries = collect_class_list_entries()
    if entries:
        L4_L6_SPELL_LISTS.update(entries)
    extra_icons = collect_icon_ids()
    if extra_icons:
        L4_L6_ICON_IDS = tuple(dict.fromkeys((*L4_L6_ICON_IDS, *extra_icons)))
    extra_followups = collect_id_set("FOLLOWUP_IDS")
    if extra_followups:
        L4_L6_FOLLOWUPS = L4_L6_FOLLOWUPS | extra_followups
    extra_areas = collect_id_set("AREA_IDS")
    if extra_areas:
        L4_L6_AREAS = L4_L6_AREAS | extra_areas
    extra_explore = collect_id_set("EXPLORATION_IDS")
    if extra_explore:
        L4_L6_EXPLORATION_SPELLS = L4_L6_EXPLORATION_SPELLS | extra_explore


_merge_discovered_l4_l6_spells()
