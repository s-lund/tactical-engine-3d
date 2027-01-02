"""SRD 5.2 Level 7–9 spell specifications, class lists, and AbilityDef factories.

Canonical rules authority: Classes -> <Class> Spell List (pp. 34–81),
Spellcasting -> Casting a Spell -> Longer Casting Times (p. 105), and
Spell Descriptions (pp. 108–175), rules/SRD_CC_v5.2.pdf (SRD 5.2);
verbatim CC-BY-4.0 attribution in repo-root NOTICE.

Implements 35 Level 7–9 spells (11 L7 + 13 L8 + 11 L9 including primary Wish
mode duplicating any L0–L8 spell). The remaining 18 of the 53 printed L7–L9
spells remain explicit `gap` rows in `srd/spell_matrix/rows/`.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

# ---------------------------------------------------------------------------
# Implemented Level 7–9 rosters (35 total: 11 L7 + 13 L8 + 11 L9)
# ---------------------------------------------------------------------------

L7_SPELLS: tuple[str, ...] = (
    "arcane_sword",
    "conjure_celestial",
    "delayed_blast_fireball",
    "divine_word",
    "finger_of_death",
    "fire_storm",
    "forcecage",
    "prismatic_spray",
    "regenerate",
    "resurrection",
    "reverse_gravity",
)

L8_SPELLS: tuple[str, ...] = (
    "antimagic_field",
    "antipathy_sympathy",
    "befuddlement",
    "dominate_monster",
    "earthquake",
    "glibness",
    "holy_aura",
    "incendiary_cloud",
    "maze",
    "mind_blank",
    "power_word_stun",
    "sunburst",
    "tsunami",
)

L9_SPELLS: tuple[str, ...] = (
    "foresight",
    "mass_heal",
    "meteor_swarm",
    "power_word_heal",
    "power_word_kill",
    "prismatic_wall",
    "storm_of_vengeance",
    "time_stop",
    "true_resurrection",
    "weird",
    "wish",
)

L7_L9_SPELLS: frozenset[str] = frozenset(L7_SPELLS + L8_SPELLS + L9_SPELLS)
L7_L9_ICON_IDS: tuple[str, ...] = L7_SPELLS + L8_SPELLS + L9_SPELLS

L7_L9_FOLLOWUPS: frozenset[str] = frozenset({
    "arcane_sword_strike",
    "conjure_celestial_move",
    "delayed_blast_fireball_detonate",
    "delayed_blast_fireball_throw",
    "dominate_monster_command",
    "earthquake_escape",
    "incendiary_cloud_steer",
    "maze_escape",
    "prismatic_wall_strike",
    "tsunami_swim",
})

L7_L9_AREAS: frozenset[str] = frozenset({
    "arcane_sword",
    "arcane_sword_strike",
    "conjure_celestial",
    "conjure_celestial_move",
    "delayed_blast_fireball",
    "delayed_blast_fireball_throw",
    "fire_storm",
    "forcecage",
    "prismatic_spray",
    "reverse_gravity",
    "earthquake",
    "incendiary_cloud",
    "incendiary_cloud_steer",
    "sunburst",
    "tsunami",
    "meteor_swarm",
    "prismatic_wall",
    "prismatic_wall_strike",
    "storm_of_vengeance",
    "weird",
})

L7_L9_CHOICE_IDS: frozenset[str] = frozenset({
    "fire_storm",
    "forcecage",
    "prismatic_wall",
    "prismatic_wall_strike",
    "meteor_swarm",
    "dominate_monster_command",
    "antipathy_sympathy",
    "wish",
})

L7_L9_EXPLORATION_SPELLS: frozenset[str] = frozenset({
    "regenerate",
    "resurrection",
    "antipathy_sympathy",
    "tsunami",
    "foresight",
    "true_resurrection",
    "mind_blank",
    "glibness",
    "mass_heal",
    "power_word_heal",
    "wish",
})

# ---------------------------------------------------------------------------
# Class spell lists (exact match to Spell Descriptions & Class Spell Lists,
# rules/SRD_CC_v5.2.pdf pp. 34–81, 108–175)
# ---------------------------------------------------------------------------

L7_L9_SPELL_LISTS: dict[str, dict[str, Any]] = {
    # Level 7 (11)
    "arcane_sword": {"name": "Arcane Sword", "level": 7, "school": "evocation", "classes": ["bard", "wizard"]},
    "conjure_celestial": {"name": "Conjure Celestial", "level": 7, "school": "conjuration", "classes": ["cleric"]},
    "delayed_blast_fireball": {"name": "Delayed Blast Fireball", "level": 7, "school": "evocation", "classes": ["sorcerer", "wizard"]},
    "divine_word": {"name": "Divine Word", "level": 7, "school": "evocation", "classes": ["cleric"]},
    "finger_of_death": {"name": "Finger of Death", "level": 7, "school": "necromancy", "classes": ["sorcerer", "warlock", "wizard"]},
    "fire_storm": {"name": "Fire Storm", "level": 7, "school": "evocation", "classes": ["cleric", "druid", "sorcerer"]},
    "forcecage": {"name": "Forcecage", "level": 7, "school": "evocation", "classes": ["bard", "warlock", "wizard"]},
    "prismatic_spray": {"name": "Prismatic Spray", "level": 7, "school": "evocation", "classes": ["bard", "sorcerer", "wizard"]},
    "regenerate": {"name": "Regenerate", "level": 7, "school": "transmutation", "classes": ["bard", "cleric", "druid"]},
    "resurrection": {"name": "Resurrection", "level": 7, "school": "necromancy", "classes": ["bard", "cleric"]},
    "reverse_gravity": {"name": "Reverse Gravity", "level": 7, "school": "transmutation", "classes": ["druid", "sorcerer", "wizard"]},
    # Level 8 (13)
    "antimagic_field": {"name": "Antimagic Field", "level": 8, "school": "abjuration", "classes": ["cleric", "wizard"]},
    "antipathy_sympathy": {"name": "Antipathy/Sympathy", "level": 8, "school": "enchantment", "classes": ["bard", "druid", "wizard"]},
    "befuddlement": {"name": "Befuddlement", "level": 8, "school": "enchantment", "classes": ["bard", "druid", "warlock", "wizard"]},
    "dominate_monster": {"name": "Dominate Monster", "level": 8, "school": "enchantment", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "earthquake": {"name": "Earthquake", "level": 8, "school": "transmutation", "classes": ["cleric", "druid", "sorcerer"]},
    "glibness": {"name": "Glibness", "level": 8, "school": "enchantment", "classes": ["bard", "warlock"]},
    "holy_aura": {"name": "Holy Aura", "level": 8, "school": "abjuration", "classes": ["cleric"]},
    "incendiary_cloud": {"name": "Incendiary Cloud", "level": 8, "school": "conjuration", "classes": ["druid", "sorcerer", "wizard"]},
    "maze": {"name": "Maze", "level": 8, "school": "conjuration", "classes": ["wizard"]},
    "mind_blank": {"name": "Mind Blank", "level": 8, "school": "abjuration", "classes": ["bard", "wizard"]},
    "power_word_stun": {"name": "Power Word Stun", "level": 8, "school": "enchantment", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "sunburst": {"name": "Sunburst", "level": 8, "school": "evocation", "classes": ["cleric", "druid", "sorcerer", "wizard"]},
    "tsunami": {"name": "Tsunami", "level": 8, "school": "conjuration", "classes": ["druid"]},
    # Level 9 (11)
    "foresight": {"name": "Foresight", "level": 9, "school": "divination", "classes": ["bard", "druid", "warlock", "wizard"]},
    "mass_heal": {"name": "Mass Heal", "level": 9, "school": "abjuration", "classes": ["cleric"]},
    "meteor_swarm": {"name": "Meteor Swarm", "level": 9, "school": "evocation", "classes": ["sorcerer", "wizard"]},
    "power_word_heal": {"name": "Power Word Heal", "level": 9, "school": "enchantment", "classes": ["bard", "cleric"]},
    "power_word_kill": {"name": "Power Word Kill", "level": 9, "school": "enchantment", "classes": ["bard", "sorcerer", "warlock", "wizard"]},
    "prismatic_wall": {"name": "Prismatic Wall", "level": 9, "school": "abjuration", "classes": ["bard", "wizard"]},
    "storm_of_vengeance": {"name": "Storm of Vengeance", "level": 9, "school": "conjuration", "classes": ["druid"]},
    "time_stop": {"name": "Time Stop", "level": 9, "school": "transmutation", "classes": ["sorcerer", "wizard"]},
    "true_resurrection": {"name": "True Resurrection", "level": 9, "school": "necromancy", "classes": ["cleric", "druid"]},
    "weird": {"name": "Weird", "level": 9, "school": "illusion", "classes": ["warlock", "wizard"]},
    "wish": {"name": "Wish", "level": 9, "school": "conjuration", "classes": ["sorcerer", "wizard"]},
}

# ---------------------------------------------------------------------------
# SpellSpec catalog (exact PDF page numbers & printed mechanics)
# ---------------------------------------------------------------------------

L7_L9_SPELL_SPECS: dict[str, SpellSpec] = {
    # Level 7 (11)
    "arcane_sword": SpellSpec("arcane_sword", "Arcane Sword", 7, "evocation", 110, "Action", 90, "V, S, M (miniature sword 250+ gp)", 250, False, True, 10, None, "4d12+mod", "force", "", False, "point"),
    "conjure_celestial": SpellSpec("conjure_celestial", "Conjure Celestial", 7, "conjuration", 118, "Action", 90, "V, S", 0, False, True, 100, "DEX", "6d12", "radiant", "+1d12 heal/dmg per slot", False, "cylinder"),
    "delayed_blast_fireball": SpellSpec("delayed_blast_fireball", "Delayed Blast Fireball", 7, "evocation", 122, "Action", 150, "V, S, M", 0, False, True, 10, "DEX", "12d6", "fire", "+1d6/slot +1d6/turn", False, "sphere"),
    "divine_word": SpellSpec("divine_word", "Divine Word", 7, "evocation", 125, "Bonus Action", 30, "V", 0, False, False, 0, "CHA", "", "", "", False, "emanation"),
    "finger_of_death": SpellSpec("finger_of_death", "Finger of Death", 7, "necromancy", 131, "Action", 60, "V, S", 0, False, False, 0, "CON", "7d8+30", "necrotic", "", False, "single"),
    "fire_storm": SpellSpec("fire_storm", "Fire Storm", 7, "evocation", 132, "Action", 150, "V, S", 0, False, False, 0, "DEX", "7d10", "fire", "", False, "cubes"),
    "forcecage": SpellSpec("forcecage", "Forcecage", 7, "evocation", 134, "Action", 100, "V, S, M (ruby dust 1,500+ gp)", 1500, True, True, 600, "CHA", "", "", "", False, "cube"),
    "prismatic_spray": SpellSpec("prismatic_spray", "Prismatic Spray", 7, "evocation", 154, "Action", 0, "V, S", 0, False, False, 0, "DEX", "12d6", "prismatic", "", False, "cone"),
    "regenerate": SpellSpec("regenerate", "Regenerate", 7, "transmutation", 158, "1 minute", 5, "V, S, M", 0, False, False, 600, None, "4d8+15", "heal", "", True, "single"),
    "resurrection": SpellSpec("resurrection", "Resurrection", 7, "necromancy", 158, "1 hour", 5, "V, S, M (diamond 1,000+ gp)", 1000, True, False, 0, None, "full", "heal", "", True, "single"),
    "reverse_gravity": SpellSpec("reverse_gravity", "Reverse Gravity", 7, "transmutation", 159, "Action", 100, "V, S, M", 0, False, True, 10, "DEX", "10d6", "bludgeoning", "", False, "cylinder"),
    # Level 8 (13)
    "antimagic_field": SpellSpec("antimagic_field", "Antimagic Field", 8, "abjuration", 109, "Action", 0, "V, S, M", 0, False, True, 600, None, "", "", "", False, "emanation"),
    "antipathy_sympathy": SpellSpec("antipathy_sympathy", "Antipathy/Sympathy", 8, "enchantment", 109, "1 hour", 60, "V, S, M", 0, False, False, 144000, "WIS", "", "", "", True, "emanation"),
    "befuddlement": SpellSpec("befuddlement", "Befuddlement", 8, "enchantment", 112, "Action", 150, "V, S, M", 0, False, False, 0, "INT", "10d12", "psychic", "", False, "single"),
    "dominate_monster": SpellSpec("dominate_monster", "Dominate Monster", 8, "enchantment", 125, "Action", 60, "V, S", 0, False, True, 600, "WIS", "", "", "L9: 8 hours", False, "single"),
    "earthquake": SpellSpec("earthquake", "Earthquake", 8, "transmutation", 127, "Action", 500, "V, S, M", 0, False, True, 10, "DEX", "12d6", "bludgeoning", "", False, "sphere"),
    "glibness": SpellSpec("glibness", "Glibness", 8, "enchantment", 136, "Action", 0, "V", 0, False, False, 600, None, "", "", "", True, "self"),
    "holy_aura": SpellSpec("holy_aura", "Holy Aura", 8, "abjuration", 141, "Action", 0, "V, S, M (reliquary 1,000+ gp)", 1000, False, True, 10, "CON", "", "", "", False, "emanation"),
    "incendiary_cloud": SpellSpec("incendiary_cloud", "Incendiary Cloud", 8, "conjuration", 142, "Action", 150, "V, S", 0, False, True, 10, "DEX", "10d8", "fire", "", False, "sphere"),
    "maze": SpellSpec("maze", "Maze", 8, "conjuration", 148, "Action", 60, "V, S", 0, False, True, 100, None, "", "", "", False, "single"),
    "mind_blank": SpellSpec("mind_blank", "Mind Blank", 8, "abjuration", 149, "Action", 5, "V, S", 0, False, False, 14400, None, "", "", "", True, "single"),
    "power_word_stun": SpellSpec("power_word_stun", "Power Word Stun", 8, "enchantment", 154, "Action", 60, "V", 0, False, False, 0, "CON", "", "", "", False, "single"),
    "sunburst": SpellSpec("sunburst", "Sunburst", 8, "evocation", 167, "Action", 150, "V, S, M", 0, False, False, 0, "CON", "12d6", "radiant", "", False, "sphere"),
    "tsunami": SpellSpec("tsunami", "Tsunami", 8, "conjuration", 171, "1 minute", 5280, "V, S", 0, False, True, 6, "STR", "6d10", "bludgeoning", "", True, "wall"),
    # Level 9 (11)
    "foresight": SpellSpec("foresight", "Foresight", 9, "divination", 134, "1 minute", 5, "V, S, M", 0, False, False, 4800, None, "", "", "", True, "single"),
    "mass_heal": SpellSpec("mass_heal", "Mass Heal", 9, "abjuration", 147, "Action", 60, "V, S", 0, False, False, 0, None, "700", "heal", "", True, "emanation"),
    "meteor_swarm": SpellSpec("meteor_swarm", "Meteor Swarm", 9, "evocation", 149, "Action", 5280, "V, S", 0, False, False, 0, "DEX", "20d6+20d6", "fire", "", False, "sphere"),
    "power_word_heal": SpellSpec("power_word_heal", "Power Word Heal", 9, "enchantment", 154, "Action", 60, "V", 0, False, False, 0, None, "full", "heal", "", True, "single"),
    "power_word_kill": SpellSpec("power_word_kill", "Power Word Kill", 9, "enchantment", 154, "Action", 60, "V", 0, False, False, 0, None, "12d12", "psychic", "", False, "single"),
    "prismatic_wall": SpellSpec("prismatic_wall", "Prismatic Wall", 9, "abjuration", 155, "Action", 60, "V, S", 0, False, False, 100, "DEX", "12d6", "prismatic", "", False, "wall"),
    "storm_of_vengeance": SpellSpec("storm_of_vengeance", "Storm of Vengeance", 9, "conjuration", 165, "Action", 5280, "V, S", 0, False, True, 10, "CON", "2d6", "thunder", "", False, "sphere"),
    "time_stop": SpellSpec("time_stop", "Time Stop", 9, "transmutation", 169, "Action", 0, "V", 0, False, False, 0, None, "", "", "", False, "self"),
    "true_resurrection": SpellSpec("true_resurrection", "True Resurrection", 9, "necromancy", 170, "1 hour", 5, "V, S, M (diamonds 25,000+ gp)", 25000, True, False, 0, None, "full", "heal", "", True, "single"),
    "weird": SpellSpec("weird", "Weird", 9, "illusion", 174, "Action", 120, "V, S", 0, False, True, 10, "WIS", "10d10", "psychic", "", False, "sphere"),
    "wish": SpellSpec("wish", "Wish", 9, "conjuration", 175, "Action", 0, "V", 0, False, False, 0, None, "", "", "Duplicates any L0–L8 spell", True, "self"),
}

# Longer-casting-time combat restriction reasons (SRD 5.2 p. 105 + Spell Descriptions).
LONG_CAST_REASONS: dict[str, str] = {
    "regenerate": "Regenerate requires a 1-minute casting time outside combat (or cast via Wish).",
    "resurrection": "Resurrection requires a 1-hour casting time outside combat (or cast via Wish).",
    "antipathy_sympathy": "Antipathy/Sympathy requires a 1-hour casting time outside combat (or cast via Wish).",
    "tsunami": "Tsunami requires a 1-minute casting time outside combat (or cast via Wish).",
    "foresight": "Foresight requires a 1-minute casting time outside combat.",
    "true_resurrection": "True Resurrection requires a 1-hour casting time outside combat.",
}

# Prismatic ray / wall ordered layers (SRD 5.2 pp. 154–156).
PRISMATIC_LAYERS: tuple[dict[str, Any], ...] = (
    {"order": 1, "name": "Red", "damage_type": "fire", "dice": (12, 6), "destroy": "cold_25", "blocks": "nonmagical_ranged"},
    {"order": 2, "name": "Orange", "damage_type": "acid", "dice": (12, 6), "destroy": "strong_wind", "blocks": "magical_ranged"},
    {"order": 3, "name": "Yellow", "damage_type": "lightning", "dice": (12, 6), "destroy": "force_60", "blocks": None},
    {"order": 4, "name": "Green", "damage_type": "poison", "dice": (12, 6), "destroy": "passwall", "blocks": None},
    {"order": 5, "name": "Blue", "damage_type": "cold", "dice": (12, 6), "destroy": "fire_25", "blocks": None},
    {"order": 6, "name": "Indigo", "damage_type": None, "dice": None, "destroy": "daylight", "blocks": "spells"},
    {"order": 7, "name": "Violet", "damage_type": None, "dice": None, "destroy": "dispel_magic", "blocks": None},
)

ANTIPATHY_CREATURE_TYPES: tuple[str, ...] = (
    "aberration", "beast", "celestial", "construct", "dragon", "elemental",
    "fey", "fiend", "giant", "humanoid", "monstrosity", "ooze", "plant", "undead",
)

DIVINE_WORD_BANISH_TYPES: frozenset[str] = frozenset({"celestial", "elemental", "fey", "fiend"})


def install_l7_l9_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register all 35 Level 7–9 spells and their combat follow-up controls."""
    # --- Level 7 (11) ---
    abilities["arcane_sword"] = definition(
        id="arcane_sword", label="Arcane Sword", kind="spell", cost="action",
        slot_level=7, concentration=True, duration_rounds=10, range_feet=90,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="arcane_sword", delivery="melee", requires_los=True,
        description="Action. 90 ft. Concentration, 1 min. Conjure a spectral sword and make a melee spell attack within 5 ft for 4d12 + spell mod Force damage. Move 30 ft & strike again as a Bonus Action.",
    )
    abilities["arcane_sword_strike"] = definition(
        id="arcane_sword_strike", label="Move & Strike (Arcane Sword)", kind="class_feature",
        cost="bonus", slot_level=0, concentration=False, duration_rounds=0, range_feet=120,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="arcane_sword", delivery="melee", requires_los=True,
        description="Bonus Action. Move your Arcane Sword up to 30 ft to a space you can see and make a melee spell attack within 5 ft (4d12 + spell mod Force).",
    )
    abilities["conjure_celestial"] = definition(
        id="conjure_celestial", label="Conjure Celestial", kind="spell", cost="action",
        slot_level=7, concentration=True, duration_rounds=100, range_feet=90,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="conjure_celestial", delivery="column", save_ability="DEX", requires_los=True,
        description="Action. 90 ft. Concentration, 10 min. 10-ft-radius, 40-ft-high Cylinder of Bright Light: allies regain 4d12 + spell mod HP; foes make DEX save or take 6d12 Radiant (half on save). +1d12/slot.",
    )
    abilities["conjure_celestial_move"] = definition(
        id="conjure_celestial_move", label="Move Celestial Pillar", kind="class_feature",
        cost="free", slot_level=0, concentration=False, duration_rounds=0, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="conjure_celestial", delivery="column", save_ability="DEX", requires_los=False,
        description="Once per turn when you move, relocate your Conjure Celestial Cylinder up to 30 ft, bathing creatures it enters in Healing or Searing Light.",
    )
    abilities["delayed_blast_fireball"] = definition(
        id="delayed_blast_fireball", label="Delayed Blast Fireball", kind="spell", cost="action",
        slot_level=7, concentration=True, duration_rounds=10, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="delayed_blast_fireball", delivery="projectile", projectile_asset="fireball",
        save_ability="DEX", requires_los=True,
        description="Action. 150 ft. Concentration, 1 min. Condense a glowing bead (base 12d6 Fire, +1d6/slot, +1d6 at the end of each of your turns). When the spell ends, explodes in a 20-ft Sphere (DEX half).",
    )
    abilities["delayed_blast_fireball_detonate"] = definition(
        id="delayed_blast_fireball_detonate", label="Detonate Delayed Fireball", kind="class_feature",
        cost="free", slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="delayed_blast_fireball", delivery="column", save_ability="DEX", requires_los=False,
        description="Drop Concentration on Delayed Blast Fireball to detonate the charged bead immediately in a 20-ft Sphere (DEX save for half Fire damage).",
    )
    abilities["delayed_blast_fireball_throw"] = definition(
        id="delayed_blast_fireball_throw", label="Grab & Throw Fireball Bead", kind="class_feature",
        cost="action", slot_level=0, concentration=False, duration_rounds=0, range_feet=40,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="delayed_blast_fireball", delivery="projectile", projectile_asset="fireball",
        save_ability="DEX", requires_los=False,
        description="Action. Touch a Delayed Blast Fireball bead: DEX save vs DC or it detonates immediately; on success, hurl it up to 40 ft where it explodes on contact.",
    )
    abilities["divine_word"] = definition(
        id="divine_word", label="Divine Word", kind="spell", cost="bonus",
        slot_level=7, concentration=False, duration_rounds=0, range_feet=30,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="divine_word", delivery="sound", save_ability="CHA", requires_los=False,
        description="Bonus Action. 30 ft. Hostile creatures make a CHA save: <=20 HP dies; 21–30 Blinded/Deafened/Stunned (1 hr); 31–40 Blinded/Deafened (10 min); 41–50 Deafened (1 min). Banishes Celestials/Elementals/Fey/Fiends.",
    )
    abilities["finger_of_death"] = definition(
        id="finger_of_death", label="Finger of Death", kind="spell", cost="action",
        slot_level=7, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="finger_of_death", delivery="column", save_ability="CON",
        requires_los=True, requires_seen=True,
        description="Action. 60 ft. CON save: 7d8 + 30 Necrotic damage (half on save). A Humanoid killed by this spell rises at the start of your next turn as a Zombie under your command.",
    )
    abilities["fire_storm"] = definition(
        id="fire_storm", label="Fire Storm", kind="spell", cost="action",
        slot_level=7, concentration=False, duration_rounds=0, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="fire_storm", delivery="column", save_ability="DEX", requires_los=False,
        description="Action. 150 ft. Arrange up to ten contiguous 10-ft Cubes of roaring flame. DEX save: 7d10 Fire damage (half on save). Ignites unattended flammable objects.",
    )
    abilities["forcecage"] = definition(
        id="forcecage", label="Forcecage", kind="spell", cost="action",
        slot_level=7, concentration=True, duration_rounds=600, range_feet=100,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="forcecage", delivery="buff", save_ability="CHA", requires_los=False,
        description="Action. 100 ft. Concentration, 1 hr. Invisible prison of force: 20-ft barred Cage or 10-ft solid Box (blocks spells/matter). Trapped foes cannot exit nonmagically (CHA save to teleport). Immune to Dispel Magic.",
    )
    abilities["prismatic_spray"] = definition(
        id="prismatic_spray", label="Prismatic Spray", kind="spell", cost="action",
        slot_level=7, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="prismatic_spray", delivery="column", save_ability="DEX", requires_los=False,
        description="Action. 60-ft Cone. DEX save + 1d8 prismatic ray per target: Red/Orange/Yellow/Green/Blue deal 12d6 elemental damage (half on save), Indigo restrains/petrifies, Violet blinds/banishes, 8 strikes twice.",
    )
    abilities["regenerate"] = definition(
        id="regenerate", label="Regenerate", kind="spell", cost="action",
        slot_level=7, concentration=False, duration_rounds=600, range_feet=5,
        touch=True, max_targets=1, target_filter="ally_or_self", multi_confirm=False,
        icon="regenerate", delivery="heal", requires_los=False,
        disabled_reason=LONG_CAST_REASONS["regenerate"],
        description="1 minute (exploration, or Wish). Touch. Target regains 4d8 + 15 HP and regains 1 HP at the start of each of its turns for 1 hour, regrowing severed body parts after 2 minutes.",
    )
    abilities["resurrection"] = definition(
        id="resurrection", label="Resurrection", kind="spell", cost="action",
        slot_level=7, concentration=False, duration_rounds=0, range_feet=5,
        touch=True, max_targets=1, target_filter="ally", multi_confirm=False,
        icon="resurrection", delivery="heal", requires_los=False,
        disabled_reason=LONG_CAST_REASONS["resurrection"],
        description="1 hour (exploration, or Wish). Touch. Revive a non-Undead creature dead <=100 years to full HP, neutralizing poisons and restoring limbs (-4 D20 Test penalty, -1/Long Rest).",
    )
    abilities["reverse_gravity"] = definition(
        id="reverse_gravity", label="Reverse Gravity", kind="spell", cost="action",
        slot_level=7, concentration=True, duration_rounds=10, range_feet=100,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="reverse_gravity", delivery="column", save_ability="DEX", requires_los=False,
        description="Action. 100 ft. Concentration, 1 min. 50-ft-radius, 100-ft-high Cylinder: unanchored creatures fall upward (DEX save if adjacent to fixed object) and hover aloft, falling for 10d6 Bludgeoning when the spell ends.",
    )

    # --- Level 8 (13) ---
    abilities["antimagic_field"] = definition(
        id="antimagic_field", label="Antimagic Field", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=600, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="antimagic_field", delivery="buff", requires_los=False,
        description="Action. Self (10-ft Emanation). Concentration, 1 hr. Suppresses ongoing spells and magic items, blocks spells/Magic actions/teleportation inside or targeting into the aura. Immune to Dispel Magic.",
    )
    abilities["antipathy_sympathy"] = definition(
        id="antipathy_sympathy", label="Antipathy/Sympathy", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=144000, range_feet=60,
        touch=False, max_targets=1, target_filter="ally_or_self", multi_confirm=False,
        icon="antipathy_sympathy", delivery="buff", save_ability="WIS", requires_los=True,
        disabled_reason=LONG_CAST_REASONS["antipathy_sympathy"],
        description="1 hour (exploration, or Wish). 60 ft. 10 days. Imbue a creature or object to repel (Antipathy: WIS save or Frightened & flee) or attract (Sympathy: WIS save or Charmed & approach) one creature type within 120 ft.",
    )
    abilities["befuddlement"] = definition(
        id="befuddlement", label="Befuddlement", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=0, range_feet=150,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="befuddlement", delivery="column", save_ability="INT",
        requires_los=True, requires_seen=True,
        description="Action. 150 ft. INT save: 10d12 Psychic damage (half on save). On fail, target cannot cast spells or take the Magic action (repeat save every 30 days, or cured by Greater Restoration, Heal, or Wish).",
    )
    abilities["dominate_monster"] = definition(
        id="dominate_monster", label="Dominate Monster", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=600, range_feet=60,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="dominate_monster", delivery="buff", save_ability="WIS",
        requires_los=True, requires_seen=True,
        description="Action. 60 ft. Concentration, 1 hr (8 hr at L9). Any creature makes a WIS save (Advantage if in combat) or is Charmed and obeys your telepathic commands. Repeats save when damaged.",
    )
    abilities["dominate_monster_command"] = definition(
        id="dominate_monster_command", label="Command Dominated Monster", kind="class_feature",
        cost="free", slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="dominate_monster", delivery="buff", requires_los=False,
        description="No action required. Issue a telepathic command (Attack, Move, Dodge, or Hold) to your dominated creature.",
    )
    abilities["earthquake"] = definition(
        id="earthquake", label="Earthquake", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=10, range_feet=500,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="earthquake", delivery="sound", save_ability="DEX", requires_los=True,
        description="Action. 500 ft. Concentration, 1 min. 100-ft-radius tremor (Difficult Terrain): DEX save on cast and end of each turn or Prone & Concentration broken; opens 1d6 fissures; deals 50 Bludgeoning to structures.",
    )
    abilities["earthquake_escape"] = definition(
        id="earthquake_escape", label="Escape Earthquake Rubble", kind="class_feature",
        cost="action", slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="earthquake", delivery="buff", requires_los=False,
        description="Action. Make a DC 20 Strength (Athletics) check to break free from collapsed rubble or an Earthquake fissure.",
    )
    abilities["glibness"] = definition(
        id="glibness", label="Glibness", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=600, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="glibness", delivery="buff", requires_los=False,
        description="Action. Self. 1 hour. Replace any Charisma check d20 roll below 15 with 15, and truth-detecting magic always indicates you are speaking truthfully.",
    )
    abilities["holy_aura"] = definition(
        id="holy_aura", label="Holy Aura", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=10, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="holy_aura", delivery="buff", save_ability="CON", requires_los=False,
        description="Action. Self (30-ft Emanation). Concentration, 1 min. Allies in aura gain Advantage on all saves and attackers have Disadvantage against them; Fiends/Undead hitting in melee make CON save or are Blinded.",
    )
    abilities["incendiary_cloud"] = definition(
        id="incendiary_cloud", label="Incendiary Cloud", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=10, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="incendiary_cloud", delivery="column", save_ability="DEX", requires_los=False,
        description="Action. 150 ft. Concentration, 1 min. 20-ft-radius Heavily Obscured ember cloud: DEX save on cast, entry, drift, or turn end for 10d8 Fire (half on save). Moves 10 ft away each turn; strong wind disperses.",
    )
    abilities["incendiary_cloud_steer"] = definition(
        id="incendiary_cloud_steer", label="Steer Incendiary Cloud", kind="class_feature",
        cost="free", slot_level=0, concentration=False, duration_rounds=0, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="incendiary_cloud", delivery="column", requires_los=False,
        description="Choose the direction your Incendiary Cloud drifts 10 ft away from you at the start of your turns.",
    )
    abilities["maze"] = definition(
        id="maze", label="Maze", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=100, range_feet=60,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="maze", delivery="buff", requires_los=True, requires_seen=True,
        description="Action. 60 ft. Concentration, 10 min. Banish one creature (no initial save) to a labyrinthine demiplane. Target takes a Study action (DC 20 Intelligence [Investigation]) to escape.",
    )
    abilities["maze_escape"] = definition(
        id="maze_escape", label="Study Maze Exit", kind="class_feature",
        cost="action", slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="maze", delivery="buff", requires_los=False,
        description="Action (Study). Make a DC 20 Intelligence (Investigation) check to escape the Maze demiplane.",
    )
    abilities["mind_blank"] = definition(
        id="mind_blank", label="Mind Blank", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=14400, range_feet=5,
        touch=True, max_targets=1, target_filter="ally_or_self", multi_confirm=False,
        icon="mind_blank", delivery="buff", requires_los=False,
        description="Action. Touch. 24 hours. Willing creature gains Immunity to Psychic damage and the Charmed condition, and blocks divination, thought-reading, scrying, and mind control (even Wish).",
    )
    abilities["power_word_stun"] = definition(
        id="power_word_stun", label="Power Word Stun", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="power_word_stun", delivery="sound", save_ability="CON",
        requires_los=True, requires_seen=True,
        description="Action. 60 ft. One creature (no initial save): if <=150 HP it is Stunned (end-of-turn CON save to end); otherwise its Speed is 0 until the start of your next turn.",
    )
    abilities["sunburst"] = definition(
        id="sunburst", label="Sunburst", kind="spell", cost="action",
        slot_level=8, concentration=False, duration_rounds=0, range_feet=150,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="sunburst", delivery="column", save_ability="CON", requires_los=False,
        description="Action. 150 ft. 60-ft-radius Sphere of sunlight: CON save for 12d6 Radiant + Blinded 1 min (repeat CON save at turn end); half damage only on save. Dispels magical Darkness.",
    )
    abilities["tsunami"] = definition(
        id="tsunami", label="Tsunami", kind="spell", cost="action",
        slot_level=8, concentration=True, duration_rounds=6, range_feet=5280,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="tsunami", delivery="column", save_ability="STR", requires_los=False,
        disabled_reason=LONG_CAST_REASONS["tsunami"],
        description="1 minute (exploration, or Wish). Concentration, 6 rounds. Towering wall of water (STR save 6d10 Bludgeoning half) moving 50 ft/turn away from you and shrinking by 50 ft & -1d10 each round.",
    )
    abilities["tsunami_swim"] = definition(
        id="tsunami_swim", label="Swim Through Tsunami", kind="class_feature",
        cost="action", slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="tsunami", delivery="buff", requires_los=False,
        description="Make a Strength (Athletics) check against the Tsunami caster's spell save DC to swim free of the wave.",
    )

    # --- Level 9 (11 incl. Wish) ---
    abilities["foresight"] = definition(
        id="foresight", label="Foresight", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=4800, range_feet=5,
        touch=True, max_targets=1, target_filter="ally_or_self", multi_confirm=False,
        icon="foresight", delivery="buff", requires_los=False,
        disabled_reason=LONG_CAST_REASONS["foresight"],
        description="1 minute (exploration). Touch. 8 hours. Willing creature has Advantage on all D20 Tests, and other creatures have Disadvantage on attack rolls against it.",
    )
    abilities["mass_heal"] = definition(
        id="mass_heal", label="Mass Heal", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="mass_heal", delivery="heal", requires_los=False,
        description="Action. 60 ft. Restore up to 700 Hit Points divided among visible creatures within range. Healed creatures also end Blinded, Deafened, and Poisoned.",
    )
    abilities["meteor_swarm"] = definition(
        id="meteor_swarm", label="Meteor Swarm", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=5280,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="meteor_swarm", delivery="projectile", projectile_asset="fireball",
        save_ability="DEX", requires_los=True,
        description="Action. 1 mile. Four blazing orbs plummet to four different points, each a 40-ft-radius Sphere. DEX save (once per creature): 20d6 Fire + 20d6 Bludgeoning (half on save).",
    )
    abilities["power_word_heal"] = definition(
        id="power_word_heal", label="Power Word Heal", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=1, target_filter="ally_or_self", multi_confirm=False,
        icon="power_word_heal", delivery="heal", requires_los=True, requires_seen=True,
        description="Action. 60 ft. One visible creature regains all Hit Points, ends Charmed, Frightened, Paralyzed, Poisoned, and Stunned, and may use its Reaction to stand if Prone.",
    )
    abilities["power_word_kill"] = definition(
        id="power_word_kill", label="Power Word Kill", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=60,
        touch=False, max_targets=1, target_filter="hostile", multi_confirm=False,
        icon="power_word_kill", delivery="sound", requires_los=True, requires_seen=True,
        description="Action. 60 ft. Compel one visible creature to die (no save): if <=100 HP it dies instantly; otherwise it takes 12d12 Psychic damage.",
    )
    abilities["prismatic_wall"] = definition(
        id="prismatic_wall", label="Prismatic Wall", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=100, range_feet=60,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="prismatic_wall", delivery="column", save_ability="DEX", requires_los=False,
        description="Action. 60 ft. 10 min (no Concentration). 7-layer iridescent wall or 30-ft globe. Foes within 20 ft CON save or Blinded; crossing triggers all intact layers Red->Violet. Immune to Antimagic Field.",
    )
    abilities["prismatic_wall_strike"] = definition(
        id="prismatic_wall_strike", label="Counter Prismatic Layer", kind="class_feature",
        cost="action", slot_level=0, concentration=False, duration_rounds=0, range_feet=120,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="prismatic_wall", delivery="column", requires_los=True,
        description="Action. Target an adjacent or visible Prismatic Wall with the specific counter for its outermost intact layer (Red: 25 Cold, Orange: Wind, Yellow: 60 Force, Green: Passwall, Blue: 25 Fire, Indigo: Daylight, Violet: Dispel Magic).",
    )
    abilities["storm_of_vengeance"] = definition(
        id="storm_of_vengeance", label="Storm of Vengeance", kind="spell", cost="action",
        slot_level=9, concentration=True, duration_rounds=10, range_feet=5280,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="storm_of_vengeance", delivery="column", save_ability="CON", requires_los=False,
        description="Action. 1 mile. Concentration, 1 min. 300-ft storm cloud escalating each turn: T1 2d6 Thunder + Deafened (CON), T2 4d6 Acid, T3 six 10d6 Lightning bolts (DEX), T4 2d6 Bludgeoning hail, T5–10 1d6 Cold blizzard + Difficult Terrain + Heavily Obscured + no ranged weapons.",
    )
    abilities["time_stop"] = definition(
        id="time_stop", label="Time Stop", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="time_stop", delivery="buff", requires_los=False,
        description="Action. Self. Freeze time for everyone else and take 1d4 + 1 turns in a row. Ends immediately if an action or effect affects another creature/worn object or you move >1,000 ft away.",
    )
    abilities["true_resurrection"] = definition(
        id="true_resurrection", label="True Resurrection", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=5,
        touch=True, max_targets=1, target_filter="ally", multi_confirm=False,
        icon="true_resurrection", delivery="heal", requires_los=False,
        disabled_reason=LONG_CAST_REASONS["true_resurrection"],
        description="1 hour (exploration). Touch. Revive a creature dead <=200 years (restoring non-Undead form and providing a new body if needed) to full HP, curing poisons, contagions, and curses with no penalty.",
    )
    abilities["weird"] = definition(
        id="weird", label="Weird", kind="spell", cost="action",
        slot_level=9, concentration=True, duration_rounds=10, range_feet=120,
        touch=False, max_targets=0, target_filter="area", multi_confirm=False,
        icon="weird", delivery="column", save_ability="WIS", requires_los=False,
        description="Action. 120 ft. Concentration, 1 min. 30-ft-radius Sphere: chosen creatures make WIS save or take 10d10 Psychic + Frightened (half damage only on save). Frightened foes repeat WIS save at turn end or take 5d10 Psychic.",
    )
    abilities["wish"] = definition(
        id="wish", label="Wish", kind="spell", cost="action",
        slot_level=9, concentration=False, duration_rounds=0, range_feet=0,
        touch=False, max_targets=1, target_filter="self", multi_confirm=False,
        icon="wish", delivery="buff", requires_los=False,
        description="Action. Self. Primary SRD mode: duplicate any implemented spell of level 8 or lower without needing slots, components, or longer casting times.",
    )
