"""Sandbox ability catalog. Mechanics from rules/SRD_CC_v5.2.pdf.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
import math
from typing import Literal

from combat import chebyshev_distance, has_ranged_disadvantage
from los import has_los, occluder_cells
from models import Unit
from srd.hide import observer_can_see
from srd.classes import kit_of_kind
from srd.dice import ability_modifier
from srd.kits import SANDBOX_BY_CLASS, SANDBOX_ROGUE, SANDBOX_WIZARD
from srd.saves import spell_save_dc
from srd.sheets import range_squares

AbilityKind = Literal["spell", "cantrip", "class_feature", "item"]
AbilityCost = Literal["action", "bonus", "free", "reaction"]
TargetFilter = Literal[
    "hostile",
    "ally_or_self",
    "ally",
    "self",
    "creature",
    "none",
    "empty_tile",
    "area",
]
Delivery = Literal["melee", "projectile", "column", "heal", "buff", "sound"]

ACTION_SPENT_REASON = "You already used your Action this turn."
BONUS_SPENT_REASON = "You already used your Bonus Action this turn."
ACTION_SURGE_MAGIC_REASON = "Action Surge cannot be the Magic action."
ALREADY_SURGED_REASON = "You already used Action Surge this turn."
NO_SLOTS_REASON = "No 1st-level slots remaining."
NO_L2_SLOTS_REASON = "Need a 2nd-level slot."
NO_L3_SLOTS_REASON = "Need a 3rd-level slot."
NO_L4_SLOTS_REASON = "Need a 4th-level slot."
NO_L5_SLOTS_REASON = "Need a 5th-level slot."
NO_L6_SLOTS_REASON = "Need a 6th-level slot."
NO_L7_SLOTS_REASON = "Need a 7th-level slot."
NO_L8_SLOTS_REASON = "Need an 8th-level slot."
NO_L9_SLOTS_REASON = "Need a 9th-level slot."
SLOT_MISSING_REASONS = {
    1: NO_SLOTS_REASON,
    2: NO_L2_SLOTS_REASON,
    3: NO_L3_SLOTS_REASON,
    4: NO_L4_SLOTS_REASON,
    5: NO_L5_SLOTS_REASON,
    6: NO_L6_SLOTS_REASON,
    7: NO_L7_SLOTS_REASON,
    8: NO_L8_SLOTS_REASON,
    9: NO_L9_SLOTS_REASON,
}
LEVELED_SPELL_REASON = "You already cast a leveled spell this turn."
WILD_SHAPE_FORM_REASON = "You cannot cast spells while in Wild Shape."
NO_CONDITION_REASON = "Nothing to cure."
NOT_HUMANOID_REASON = "That creature is not a Humanoid."
FONT_NO_SLOT_REASON = "No 1st-level slot to convert."
FONT_FULL_REASON = "You already have all your 1st-level slots."
FONT_POINTS_REASON = "Need 2 Sorcery Points."
NO_FLAME_BLADE_REASON = "Cast Flame Blade first."
NO_SPIRIT_WEAPON_REASON = "Spiritual Weapon is not out."
GUIDANCE_NEED_SKILL_REASON = "Choose a skill."
FULL_HP_REASON = "That creature is already at full Hit Points."
NO_INJURED_REASON = "No injured ally in reach."
NO_TARGET_REASON = "No creature in range."
SELF_FULL_HP_REASON = "You are already at full Hit Points."
NO_USES_REASON = "No uses remaining."
NO_POOL_REASON = "No healing power remaining."
NO_FLAME_REASON = "Light Produce Flame first."
NO_WEAPON_HIT_REASON = "Hit a creature with a weapon this turn first."
MAGE_ARMOR_ARMORED_REASON = "That creature is wearing armor."
BARDIC_SELF_REASON = "Choose another creature you can see or hear."
MAGIC_MISSILE_ONE_TARGET_REASON = "All three darts must hit one creature."
MAGIC_MISSILE_MAX_TARGETS = 3
MAGIC_MISSILE_DARTS = 3
# Playing the Game → Actions, rules/SRD_CC_v5.2.pdf.
DASH_DESCRIPTION = (
    "Spend your Action. For the rest of this turn, gain extra movement equal to your Speed."
)
# Rules Glossary → Dodge [Action], rules/SRD_CC_v5.2.pdf.
DODGE_DESCRIPTION = (
    "Spend your Action. Until the start of your next turn, attacks against you have Disadvantage "
    "if you can see the attacker, and you make Dexterity saving throws with Advantage."
)


@dataclass(frozen=True, slots=True)
class AbilityDef:
    id: str
    label: str
    kind: AbilityKind
    cost: AbilityCost
    slot_level: int
    concentration: bool
    duration_rounds: int
    range_feet: int
    touch: bool
    max_targets: int
    target_filter: TargetFilter
    multi_confirm: bool
    icon: str
    delivery: Delivery
    # Short player-facing line. Spell Descriptions, rules/SRD_CC_v5.2.pdf.
    description: str
    metamagic: str = ''
    paid_slot_level: int | None = None
    projectile_asset: str | None = None
    save_ability: str | None = None
    # "see" requires LOS. Touch does not.
    requires_los: bool = True
    # Spell Descriptions that name "a creature you can see".
    requires_seen: bool = False
    # Sandbox cannot run this honestly. Stays on the bar.
    disabled_reason: str | None = None
    # feature_uses key (Second Wind, Lay on Hands, …).
    resource: str | None = None
    resource_cost: int = 1


ABILITIES: dict[str, AbilityDef] = {
    # Fireball131, SRD_CC_v5.2.pdf; NOTICE.
    'fireball': AbilityDef(
    id='fireball', label='Fireball', kind='spell', cost='action', slot_level=3,
    concentration=False, duration_rounds=0, touch=False, multi_confirm=False,
    range_feet=150, max_targets=0, target_filter='area', icon='fireball',
    delivery='projectile', save_ability='DEX', requires_los=False,
    description='Action. Choose a point within 150 feet. Each creature in a '
    '20-foot-radius Sphere makes a Dexterity save: 8d6 Fire damage, half on success. '
    'Flammable objects that are not worn or carried start burning.'),
    # Spell Descriptions: Fly p133, rules/SRD_CC_v5.2.pdf; see NOTICE.
    'fly': AbilityDef(id='fly', label='Fly', kind='spell', cost='action',
        slot_level=3, concentration=True, duration_rounds=100, range_feet=5,
        touch=True, max_targets=1, target_filter='ally_or_self', multi_confirm=True,
        icon='fly', delivery='buff', requires_los=False,
        description='Touch a willing hero to grant a Fly Speed of 60 feet and hover for up to 10 minutes. Concentration. When the spell ends, an airborne target falls unless it can stop the fall.'),
    "fire_bolt": AbilityDef(
        id="fire_bolt",
        label="Fire Bolt",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="fire_bolt",
        delivery="projectile",
        description="Ranged spell attack, 120 ft. 1d10 Fire on a hit.",
        projectile_asset="fire_bolt",
        requires_los=True,
    ),
    "sacred_flame": AbilityDef(
        id="sacred_flame",
        label="Sacred Flame",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="sacred_flame",
        delivery="column",
        description="60 ft. Dexterity save. 1d8 Radiant on a failed save.",
        save_ability="DEX",
        requires_los=True,
        requires_seen=True,
    ),
    "guidance": AbilityDef(
        id="guidance",
        label="Guidance",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="guidance",
        delivery="buff",
        description="Touch. +1d4 to a chosen skill check. Concentration.",
        requires_los=False,
    ),
    "thaumaturgy": AbilityDef(
        id="thaumaturgy",
        label="Thaumaturgy",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="thaumaturgy",
        delivery="sound",
        description="Action. 30 ft. 1 minute (V). Booming Voice grants Advantage on Charisma (Intimidation) checks and echoes like thunder.",
        requires_los=False,
    ),
    "bless": AbilityDef(
        id="bless",
        label="Bless",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=3,
        target_filter="ally_or_self",
        multi_confirm=True,
        icon="bless",
        delivery="buff",
        description="Action. Up to 3 creatures. +1d4 to attack rolls and saves. Concentration.",
        requires_los=True,
    ),
    "cure_wounds": AbilityDef(
        id="cure_wounds",
        label="Cure Wounds",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="cure_wounds",
        delivery="heal",
        description="Action. Touch. Restore 2d8 plus your spellcasting modifier Hit Points.",
        requires_los=False,
    ),
    "guiding_bolt": AbilityDef(
        id="guiding_bolt",
        label="Guiding Bolt",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="guiding_bolt",
        delivery="projectile",
        description="Ranged spell attack, 120 ft. 4d6 Radiant on a hit, then Advantage on the next attack against the target.",
        projectile_asset="guiding_bolt",
        requires_los=True,
    ),
    "shield_of_faith": AbilityDef(
        id="shield_of_faith",
        label="Shield of Faith",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=True,
        duration_rounds=100,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="shield_of_faith",
        delivery="buff",
        description="Bonus Action. +2 AC. Concentration.",
        requires_los=True,
    ),
    "second_wind": AbilityDef(
        id="second_wind",
        label="Second Wind",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="second_wind",
        delivery="heal",
        description="Bonus Action. Regain 1d10 plus your Fighter level Hit Points.",
        requires_los=False,
        resource="second_wind",
    ),
    "action_surge": AbilityDef(
        id="action_surge",
        label="Action Surge",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="action_surge",
        delivery="sound",
        # Fighter Features → Level 2: Action Surge, rules/SRD_CC_v5.2.pdf.
        description="Take one additional Action this turn, except Magic. 1/rest.",
        requires_los=False,
        resource="action_surge",
    ),
    "cunning_action": AbilityDef(
        id="cunning_action",
        label="Cunning Action",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="cunning_action",
        delivery="sound",
        # Rogue Features → Level 2: Cunning Action, rules/SRD_CC_v5.2.pdf.
        description="Bonus Action: Dash. Hide is a separate Bonus Action. Disengage is not live.",
        requires_los=False,
    ),
    "potion_healing": AbilityDef(
        id="potion_healing",
        label="Potion of Healing",
        kind="item",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="potion_healing",
        delivery="heal",
        # Equipment → Potion of Healing, rules/SRD_CC_v5.2.pdf.
        description="Bonus Action. Drink or administer. Regain 2d4+2 Hit Points.",
        requires_los=False,
        resource="potion_healing",
    ),
    "alchemists_fire": AbilityDef(
        id="alchemists_fire",
        label="Alchemist's Fire",
        kind="item",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=20,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="alchemists_fire",
        delivery="projectile",
        projectile_asset="fire_bolt",
        # Equipment -> Alchemist's Fire (p. 94) + Burning (p. 178), rules/SRD_CC_v5.2.pdf.
        description="Replaces one attack (or Action). 20 ft. Target makes a Dexterity save (DC 8 + DEX + PB) or takes 1d4 Fire damage and starts Burning (1d4 Fire at start of turn).",
        requires_los=True,
        resource="alchemists_fire",
    ),
    "oil_flask": AbilityDef(
        id="oil_flask",
        label="Flask of Oil",
        kind="item",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=20,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="oil_flask",
        delivery="projectile",
        projectile_asset="fire_bolt",
        # Equipment -> Oil (pp. 98-99), rules/SRD_CC_v5.2.pdf.
        description="Replaces one attack (or Action). 20 ft. Target makes a Dexterity save (DC 8 + DEX + PB) or is coated in Oil (1 min; +5 extra Fire damage once on the next Fire hit).",
        requires_los=True,
        resource="oil_flask",
    ),
    "extinguish_burning": AbilityDef(
        id="extinguish_burning",
        label="Extinguish Flames",
        kind="utility",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="second_wind",
        delivery="heal",
        # Rules Glossary -> Burning [Hazard] (p. 178), rules/SRD_CC_v5.2.pdf.
        description="Spend an Action to extinguish the Burning hazard on yourself.",
        requires_los=False,
    ),
    "wand_magic_missiles": AbilityDef(
        id="wand_magic_missiles",
        label="Wand of Magic Missiles",
        kind="item",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="wand_magic_missiles",
        delivery="projectile",
        projectile_asset="mage_bolt",
        # Magic Items → Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf.
        description="Action. Expend 1 charge to cast Magic Missile. 7 charges.",
        requires_los=True,
        requires_seen=True,
        resource="wand_charges",
    ),
    "light": AbilityDef(
        id="light",
        label="Light",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=True,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="light",
        delivery="sound",
        description="Action. Touch an object. Bright Light 20 ft.",
        requires_los=False,
        disabled_reason="No objects to light in this fight.",
    ),
    "mage_hand": AbilityDef(
        id="mage_hand",
        label="Mage Hand",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="mage_hand",
        delivery="sound",
        description="Action. 30 ft. Spectral hand that manipulates objects.",
        requires_los=False,
        disabled_reason="No objects to manipulate in this fight.",
    ),
    "mage_armor": AbilityDef(
        id="mage_armor",
        label="Mage Armor",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=4800,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="mage_armor",
        delivery="buff",
        description="Action. Touch. Base AC becomes 13 plus Dexterity modifier for 8 hours.",
        requires_los=False,
    ),
    "magic_missile": AbilityDef(
        id="magic_missile",
        label="Magic Missile",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="magic_missile",
        delivery="projectile",
        description="Action. 120 ft. Three darts, 1d4+1 Force each. Automatic hit. All three darts hit one creature.",
        projectile_asset="mage_bolt",
        requires_los=True,
    ),
    "sleep": AbilityDef(
        id="sleep",
        label="Sleep",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="sleep",
        delivery="buff",
        description="Action. 60 ft. 5-ft Sphere. Wisdom save or Incapacitated, then Unconscious.",
        requires_los=True,
        disabled_reason="Area spells are not in this fight.",
    ),
    "thunderwave": AbilityDef(
        id="thunderwave",
        label="Thunderwave",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=15,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="thunderwave",
        delivery="sound",
        description="Action. 15-ft Cube. Constitution save. 2d8 Thunder and push 10 ft.",
        save_ability="CON",
        requires_los=False,
        disabled_reason="Area spells are not in this fight.",
    ),
    "arcane_recovery": AbilityDef(
        id="arcane_recovery",
        label="Arcane Recovery",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="arcane_recovery",
        delivery="buff",
        description="Short Rest. Recover expended spell slots (half Wizard level, round up).",
        requires_los=False,
    ),
    "prestidigitation": AbilityDef(
        id="prestidigitation",
        label="Prestidigitation",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=10,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="prestidigitation",
        delivery="sound",
        description="Action. 10 ft. Light or snuff a held torch (Fire Play) or create a harmless magical sensory trick.",
        requires_los=False,
    ),
    "shocking_grasp": AbilityDef(
        id="shocking_grasp",
        label="Shocking Grasp",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="shocking_grasp",
        delivery="melee",
        description="Melee spell attack. 1d8 Lightning on a hit. No Opportunity Attacks until its next turn.",
        requires_los=False,
    ),
    "sorcerous_burst": AbilityDef(
        id="sorcerous_burst",
        label="Sorcerous Burst",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="sorcerous_burst",
        delivery="projectile",
        description="Ranged spell attack, 120 ft. 1d8 Fire on a hit. A face of 8 explodes another d8.",
        projectile_asset="fire_bolt",
        requires_los=True,
    ),
    "burning_hands": AbilityDef(
        id="burning_hands",
        label="Burning Hands",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=15,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="burning_hands",
        delivery="sound",
        description="Action. 15-ft Cone. Dexterity save. 3d6 Fire, half on a success.",
        save_ability="DEX",
        requires_los=False,
        disabled_reason="Area spells are not in this fight.",
    ),
    "detect_magic": AbilityDef(
        id="detect_magic",
        label="Detect Magic",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=100,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="detect_magic",
        delivery="buff",
        description="Action. Sense magical effects within 30 ft. Concentration.",
        requires_los=False,
        disabled_reason="No magic auras to sense in this fight.",
    ),
    "innate_sorcery": AbilityDef(
        id="innate_sorcery",
        label="Innate Sorcery",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="innate_sorcery",
        delivery="buff",
        description="Bonus Action. 1 minute. +1 spell save DC and Advantage on Sorcerer spell attacks.",
        requires_los=False,
        resource="innate_sorcery",
    ),
    "dancing_lights": AbilityDef(
        id="dancing_lights",
        label="Dancing Lights",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=True,
        duration_rounds=10,
        range_feet=120,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="dancing_lights",
        delivery="buff",
        description="Action. 120 ft. Up to four hovering lights. Concentration.",
        requires_los=False,
        disabled_reason="No lighting combat in this fight.",
    ),
    "vicious_mockery": AbilityDef(
        id="vicious_mockery",
        label="Vicious Mockery",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="vicious_mockery",
        delivery="sound",
        description="60 ft. Wisdom save. 1d6 Psychic and Disadvantage on its next attack.",
        save_ability="WIS",
        requires_los=True,
    ),
    "charm_person": AbilityDef(
        id="charm_person",
        label="Charm Person",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=600,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="charm_person",
        delivery="buff",
        description="Action. 30 ft. Wisdom save or Charmed for 1 hour.",
        save_ability="WIS",
        requires_los=True,
        disabled_reason="Charmed is not in this fight.",
    ),
    "color_spray": AbilityDef(
        id="color_spray",
        label="Color Spray",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=15,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="color_spray",
        delivery="sound",
        description="Action. 15-ft Cone. Constitution save or Blinded until the end of your next turn.",
        save_ability="CON",
        requires_los=False,
        disabled_reason="Area spells are not in this fight.",
    ),
    "dissonant_whispers": AbilityDef(
        id="dissonant_whispers",
        label="Dissonant Whispers",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="dissonant_whispers",
        delivery="sound",
        description="Action. 60 ft. Wisdom save. 3d6 Psychic, half on a success.",
        save_ability="WIS",
        requires_los=True,
    ),
    "healing_word": AbilityDef(
        id="healing_word",
        label="Healing Word",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="healing_word",
        delivery="heal",
        description="Bonus Action. 60 ft. Restore 2d4 plus your spellcasting modifier Hit Points.",
        requires_los=True,
    ),
    "bardic_inspiration": AbilityDef(
        id="bardic_inspiration",
        label="Bardic Inspiration",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=600,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="ally",
        multi_confirm=False,
        icon="bardic_inspiration",
        delivery="buff",
        description="Bonus Action. 60 ft. Give another creature a d6 to add to a failed d20 test.",
        requires_los=True,
        resource="bardic",
    ),
    "lay_on_hands": AbilityDef(
        id="lay_on_hands",
        label="Lay On Hands",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="lay_on_hands",
        delivery="heal",
        description="Bonus Action. Touch. Draw Hit Points from a pool equal to five times your Paladin level.",
        requires_los=False,
        resource="lay_on_hands",
    ),
    "heroism": AbilityDef(
        id="heroism",
        label="Heroism",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="heroism",
        delivery="buff",
        description="Action. Touch. Immune to Frightened. Temporary Hit Points equal to your spellcasting modifier each turn. Concentration.",
        requires_los=False,
    ),
    "searing_smite": AbilityDef(
        id="searing_smite",
        label="Searing Smite",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=False,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="searing_smite",
        delivery="melee",
        description="Bonus Action after a melee hit. Extra 1d6 Fire, then 1d6 Fire each turn (Constitution save ends).",
        save_ability="CON",
        requires_los=False,
    ),
    "druidcraft": AbilityDef(
        id="druidcraft",
        label="Druidcraft",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="druidcraft",
        delivery="sound",
        description="Action. 30 ft. Light or snuff a held torch (Fire Play), predict 24-hour weather outside combat, or create a harmless nature sign.",
        requires_los=False,
    ),
    "produce_flame": AbilityDef(
        id="produce_flame",
        label="Produce Flame",
        kind="cantrip",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="produce_flame",
        delivery="buff",
        description="Bonus Action. Flame in hand, 10 minutes. Then Hurl Flame as a Magic action.",
        requires_los=False,
    ),
    "hurl_flame": AbilityDef(
        id="hurl_flame",
        label="Hurl Flame",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="produce_flame",
        delivery="projectile",
        description="Magic action. 60 ft. Ranged spell attack. 1d8 Fire on a hit.",
        projectile_asset="fire_bolt",
        requires_los=True,
    ),
    "animal_friendship": AbilityDef(
        id="animal_friendship",
        label="Animal Friendship",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="animal_friendship",
        delivery="buff",
        description="Action. 30 ft. A Beast, Wisdom save or Charmed for 24 hours.",
        save_ability="WIS",
        requires_los=True,
        disabled_reason="No Beasts to charm in this fight.",
    ),
    "faerie_fire": AbilityDef(
        id="faerie_fire",
        label="Faerie Fire",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="faerie_fire",
        delivery="buff",
        description="Action. 60 ft. 20-ft Cube. Dexterity save or outlined; attacks have Advantage. Concentration.",
        save_ability="DEX",
        requires_los=True,
        disabled_reason="Area spells are not in this fight.",
    ),
    "speak_with_animals": AbilityDef(
        id="speak_with_animals",
        label="Speak with Animals",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=100,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="speak_with_animals",
        delivery="buff",
        description="Action. 10 minutes. Speak with Beasts. Always prepared (Druidic).",
        requires_los=False,
        disabled_reason="No Beasts to talk to in this fight.",
    ),
    "hunters_mark": AbilityDef(
        id="hunters_mark",
        label="Hunter's Mark",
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
        icon="hunters_mark",
        delivery="buff",
        description="Bonus Action. 90 ft. Extra 1d6 Force when you hit the marked creature. Concentration.",
        requires_los=True,
        resource="hunters_mark_free",
    ),
    "ensnaring_strike": AbilityDef(
        id="ensnaring_strike",
        label="Ensnaring Strike",
        kind="spell",
        cost="bonus",
        slot_level=1,
        concentration=True,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="ensnaring_strike",
        delivery="buff",
        description="Bonus Action after a weapon hit. Strength save or Restrained, 1d6 Piercing each turn.",
        save_ability="STR",
        requires_los=False,
        disabled_reason="Restrained is not in this fight.",
    ),
}

from srd.l2_abilities import extra_abilities as _l2_extra

ABILITIES.update(_l2_extra(AbilityDef))
from srd.c5_spell_catalog import install as _install_c5_spells
_install_c5_spells(ABILITIES, AbilityDef)
from srd.status_catalog import install as _install_status, STATUS_SPELLS, CONTEXT_ACTIONS
from srd.status import charmed_by
_install_status(ABILITIES, AbilityDef)
from srd.c2_catalog import install as _install_c2, C2_SPELLS
_install_c2(ABILITIES, AbilityDef)
from srd.barbarian import install_abilities as _install_barbarian, raging
_install_barbarian(ABILITIES, AbilityDef)
from srd.c1_catalog import install as _install_c1
_install_c1(ABILITIES, AbilityDef)
from srd.wave_b import install as _install_wave_b
_install_wave_b(ABILITIES, AbilityDef)
from srd.wave_c import install as _install_wave_c
_install_wave_c(ABILITIES, AbilityDef)
from srd.wave_d import install as _install_wave_d
_install_wave_d(ABILITIES, AbilityDef)
from srd.w4_utility import install as _install_w4_utility
_install_w4_utility(ABILITIES, AbilityDef)
from srd.w4_divination import install as _install_w4_divination
_install_w4_divination(ABILITIES, AbilityDef)
from srd.w4_survival import install as _install_w4_survival
_install_w4_survival(ABILITIES, AbilityDef)
from srd.w4_wards import install as _install_w4_wards
_install_w4_wards(ABILITIES, AbilityDef)
from srd.w4_social import install as _install_w4_social
_install_w4_social(ABILITIES, AbilityDef)
from srd.w4_illusion import install as _install_w4_illusion
_install_w4_illusion(ABILITIES, AbilityDef)
from srd.wave_d2 import install as _install_wave_d2
_install_wave_d2(ABILITIES, AbilityDef)

KIND_ABILITIES: dict[str, tuple[str, ...]] = {
    **{class_id: loadout.bar for class_id, loadout in SANDBOX_BY_CLASS.items()},
    "mage": SANDBOX_WIZARD.bar,
    "elf_rogue": SANDBOX_ROGUE.bar,
}

BUFF_CONDITION = {
    "bless": "blessed",
    "guidance": "guidance",
    "shield_of_faith": "shield_of_faith",
    "mage_armor": "mage_armor",
    "innate_sorcery": "innate_sorcery",
    "heroism": "heroism",
    "hunters_mark": "hunters_mark",
    "bardic_inspiration": "bardic_inspiration",
    "produce_flame": "produce_flame",
    "searing_smite": "searing_smite",
    "ensnaring_strike": "ensnaring_strike",
    "blur": "blur",
    "hold_person": "paralyzed",
    "magic_weapon": "magic_weapon",
    "flame_blade": "flame_blade",
    "shining_smite": "shining_smite",
    "mind_spike": "mind_spike",
    "ray_of_enfeeblement": "enfeebled",
    "spiritual_weapon": "spiritual_weapon",
    "barkskin": "barkskin",
}

# Guiding Bolt: rest of this player side + next full player side.
GUIDING_BOLT_SIDES = 2


def weapon_description(unit: Unit) -> str:
    """Equipment → Weapons, rules/SRD_CC_v5.2.pdf. No Weapon Mastery claims."""
    if unit.attack_kind == "ranged_weapon":
        kind_label = "Ranged"
    elif unit.attack_kind == "ranged_spell":
        kind_label = "Ranged spell"
    else:
        kind_label = "Melee"
    dtype = unit.damage_type.strip()
    if dtype:
        dtype = dtype[0].upper() + dtype[1:]
    damage = f"{unit.damage_dice}d{unit.damage_die}" if unit.damage_dice else str(max(0, unit.damage_modifier))
    line = f"{kind_label} {damage} {dtype}."
    from srd.wild_shape import active_form
    form = active_form(unit)
    if form is not None and form.id == 'black_bear':
        return f"{line} Multiattack allows two Rends with one Action."
    if form is not None and form.id == 'wolf':
        return f"{line} A hit knocks Medium or smaller creatures Prone."
    if "finesse" in unit.weapon_properties:
        return f"{line} Finesse."
    return line


def granted_ability_ids(kind: str, class_kit: str = "") -> tuple[str, ...]:
    kit = kit_of_kind(kind, class_kit)
    if kit and kit in KIND_ABILITIES:
        return KIND_ABILITIES[kit]
    return KIND_ABILITIES.get(kind, ())


# Magic Items → Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248.
# Charge choices share the stored item's grant, icon and resolver.
for _charges in (2, 3):
    _wand = ABILITIES["wand_magic_missiles"]
    ABILITIES[f"wand_magic_missiles_{_charges}"] = replace(
        _wand, id=f"wand_magic_missiles_{_charges}",
        label=f"Wand of Magic Missiles ({_charges} charges)",
        resource_cost=_charges,
        description=f"Action. Expend {_charges} charges. {_charges + 2} darts, "
                    "1d4+1 Force each. Automatic hit. 120 ft.",
    )


# Classes → Rogue → Steady Aim / Life Domain → Preserve Life, SRD_CC_v5.2.pdf.
ABILITIES['steady_aim'] = AbilityDef('steady_aim', 'Steady Aim', 'class_feature', 'bonus',
    0, False, 0, 0, False, 1, 'self', False, 'steady_aim', 'buff',
    'Bonus Action before moving. Advantage on your next attack this turn; Speed becomes 0 until turn ends.')
ABILITIES['preserve_life'] = AbilityDef('preserve_life', 'Preserve Life', 'class_feature', 'action',
    0, False, 0, 30, False, 99, 'none', False, 'preserve_life', 'heal',
    'Magic Action and Channel Divinity. Allocate 5 × Cleric level HP within 30 feet, up to half each creature’s maximum HP.',
    resource='channel_divinity', requires_los=False)


ABILITIES['bardic_inspiration'] = replace(ABILITIES['bardic_inspiration'], target_filter='creature')
for _spark_id in ('divine_spark_heal', 'divine_spark_harm'):
    ABILITIES[_spark_id] = replace(ABILITIES[_spark_id], target_filter='creature', requires_seen=True)
ABILITIES['divine_spark_harm'] = replace(ABILITIES['divine_spark_harm'],
    description='Magic Action. Another visible creature within 30 ft. Constitution save. 1d8 + Wisdom modifier Radiant damage, half on success. Channel Divinity.')
ABILITIES['divine_spark_necrotic'] = replace(ABILITIES['divine_spark_harm'],
    id='divine_spark_necrotic', label='Divine Spark (Necrotic)',
    description=ABILITIES['divine_spark_harm'].description.replace('Radiant', 'Necrotic').replace('radiant', 'necrotic'))
ABILITIES['divine_spark_harm'] = replace(ABILITIES['divine_spark_harm'], label='Divine Spark (Radiant)')
ABILITIES['turn_undead'] = replace(ABILITIES['turn_undead'], target_filter='creature',
    multi_confirm=True, max_targets=99)
ABILITIES['authored_interaction'] = AbilityDef('authored_interaction', 'Interact', 'class_feature', 'free',
    0, False, 0, 5, True, 1, 'none', False, 'fast_hands', 'buff',
    'Choose a nearby authored lock, trap, pocket, object or jump. Thief Fast Hands offers eligible Bonus Actions.')
for _key, _item in list(ABILITIES.items()):
    if _item.kind == 'item' and _item.cost == 'action':
        ABILITIES['fast_hands_' + _key] = replace(_item, id='fast_hands_' + _key,
            label=_item.label + ' (Bonus Action)', cost='bonus', icon='fast_hands',
            description='Fast Hands: Bonus Action. ' + _item.description.removeprefix('Action. '))


from srd.focused_spells import install as install_focused
install_focused(ABILITIES, AbilityDef)


def granted_ability_ids_for(unit: Unit) -> tuple[str, ...]:
    from srd.c1_choices import sync
    sync(unit)
    if unit.granted_abilities:
        base = tuple(ability_id for ability_id in unit.granted_abilities if ability_id in ABILITIES)
    else:
        base = granted_ability_ids(unit.kind, unit.class_kit)
    if "wand_magic_missiles" in base and not unit.feature_uses.get("wand_destroyed"):
        base = (*base, "wand_magic_missiles_2", "wand_magic_missiles_3")
    if 'divine_spark_harm' in base:
        base = (*base, 'divine_spark_necrotic')
    from srd.c1_support import thief
    if thief(unit):
        base = (*base, *('fast_hands_' + key for key in base if 'fast_hands_' + key in ABILITIES))
    base = tuple(key for key in base if key != 'exhale_dragon_breath')
    from srd.feature_rules import is_subclass
    if kit_of_kind(unit.kind, unit.class_kit) == 'rogue' and unit.class_level >= 3:
        base = (*base, 'steady_aim')
    if is_subclass(unit, 'cleric', 'life_domain'):
        base = (*base, 'preserve_life')
    if is_subclass(unit, 'druid', 'circle_of_the_land'):
        base = (*base, 'lands_aid')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 5:
        base = (*base, 'font_convert_slot_3', 'font_create_slot_3')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 7:
        base = (*base, 'font_convert_slot_4', 'font_create_slot_4')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 9:
        base = (*base, 'font_convert_slot_5', 'font_create_slot_5')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 11:
        base = (*base, 'font_convert_slot_6')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 13:
        base = (*base, 'font_convert_slot_7')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 15:
        base = (*base, 'font_convert_slot_8')
    if kit_of_kind(unit.kind, unit.class_kit) == 'sorcerer' and unit.class_level >= 17:
        base = (*base, 'font_convert_slot_9')
    if kit_of_kind(unit.kind, unit.class_kit) == 'bard' and unit.class_level >= 5:
        base = (*base, 'font_of_inspiration')
    if kit_of_kind(unit.kind, unit.class_kit) == 'druid' and unit.class_level >= 5:
        base = (*base, 'wild_resurgence_shape', 'wild_resurgence_slot')
    _kit = kit_of_kind(unit.kind, unit.class_kit)
    if _kit == 'paladin' and unit.class_level >= 9:
        base = (*base, 'abjure_foes')
    if _kit == 'barbarian' and unit.class_level >= 9:
        base = (*base, 'brutal_strike')
    if _kit == 'fighter' and unit.class_level >= 9:
        base = (*base, 'tactical_master')
    if _kit == 'ranger' and unit.class_level >= 10:
        base = (*base, 'tireless')
    if _kit == 'cleric' and unit.class_level >= 10:
        base = (*base, 'divine_intervention')
    if _kit == 'druid' and unit.subclass == 'circle_of_the_land' and unit.class_level >= 6:
        base = (*base, 'natural_recovery_cast')
    if _kit == 'sorcerer' and unit.class_level >= 7:
        base = (*base, 'sorcery_incarnate')
    # Levels 13–20 (Tier 4) active class features & Epic Boons.
    if _kit == 'barbarian' and unit.subclass == 'berserker' and unit.class_level >= 14:
        base = (*base, 'intimidating_presence')
    if _kit == 'druid' and unit.subclass == 'circle_of_the_land' and unit.class_level >= 14:
        base = (*base, 'natures_sanctuary', 'move_natures_sanctuary')
    if _kit == 'druid' and unit.class_level >= 20:
        base = (*base, 'nature_magician')
    if _kit == 'monk' and unit.subclass == 'warrior_of_the_open_hand' and unit.class_level >= 17:
        base = (*base, 'quivering_palm_end')
    if _kit == 'monk' and unit.class_level >= 18:
        base = (*base, 'superior_defense')
    if _kit == 'paladin' and unit.subclass == 'devotion' and unit.class_level >= 20:
        base = (*base, 'holy_nimbus')
        if 'holy_nimbus' in unit.conditions:
            base = (*base, 'end_holy_nimbus')
    if _kit == 'ranger' and unit.class_level >= 14:
        base = (*base, 'natures_veil')
    if _kit == 'sorcerer' and unit.subclass == 'draconic_sorcery' and unit.class_level >= 14:
        base = (*base, 'dragon_wings')
        if 'dragon_wings' in unit.conditions:
            base = (*base, 'end_dragon_wings')
    if _kit == 'wizard' and unit.subclass == 'evoker' and unit.class_level >= 14:
        base = (*base, 'overchannel')
    if 'etherealness' in unit.conditions:
        base = (*base, 'end_etherealness')
    from srd.feature_rules import has_feat as _has_feat_grant
    if _has_feat_grant(unit, 'boon_of_the_night_spirit'):
        base = (*base, 'merge_with_shadows')
    if _has_feat_grant(unit, 'boon_of_dimensional_travel'):
        base = (*base, 'blink_steps')
    if 'dragons_breath' in unit.conditions:
        base = (*base,'exhale_dragon_breath')
    from srd.focused_spells import mode, natural_profile
    if mode(unit):
        base = (*base, 'alter_self_change')
        if natural_profile(unit):
            base = (*base, 'alter_self_strike')
    from srd.wave_b import WAVE_B_FOLLOWUPS
    from srd.wave_c import WAVE_C_FOLLOWUPS
    from srd.wave_d import WAVE_D_FOLLOWUPS
    from srd.wave_d2 import WAVE_D2_FOLLOWUPS
    from srd.w4_utility import W4_UTILITY_FOLLOWUPS
    from srd.w4_illusion import W4_BATCH_E_FOLLOWUPS
    from srd.c5_l3_spells import C5_L3_FOLLOWUPS
    from srd.c5_l3_remaining import L3_REMAINING_FOLLOWUPS
    from srd.c5_l4_l6_spells import L4_L6_FOLLOWUPS
    from srd.spells_l7_l9 import L7_L9_FOLLOWUPS
    base = tuple(
        key for key in base
        if key not in WAVE_B_FOLLOWUPS and key not in WAVE_C_FOLLOWUPS
        and key not in WAVE_D_FOLLOWUPS and key not in W4_UTILITY_FOLLOWUPS
        and key not in W4_BATCH_E_FOLLOWUPS and key not in C5_L3_FOLLOWUPS
        and key not in L3_REMAINING_FOLLOWUPS and key not in L4_L6_FOLLOWUPS
        and key not in L7_L9_FOLLOWUPS
        and (key not in WAVE_D2_FOLLOWUPS or (key == 'familiar_help' and unit.summon_kind == 'familiar'))
    )
    active_areas = {a.ability_id for a in unit.area_effects}
    if 'flaming_sphere' in active_areas:
        base = (*base, 'move_flaming_sphere')
    if 'gust_of_wind' in active_areas:
        base = (*base, 'redirect_gust_of_wind')
    if 'moonbeam' in active_areas:
        base = (*base, 'move_moonbeam')
    if 'dancing_lights' in active_areas:
        base = (*base, 'move_dancing_lights')
    if 'silent_image' in active_areas:
        base = (*base, 'move_silent_image')
    if 'conjure_animals' in active_areas:
        base = (*base, 'move_conjure_animals')
    if 'major_image' in active_areas:
        base = (*base, 'move_major_image')
    if 'gaseous_form' in unit.conditions:
        base = (*base, 'end_gaseous_form')
    if 'melded_in_stone' in unit.conditions:
        base = (*base, 'exit_meld_into_stone')
    if unit.spell_modifiers.get('animated_undead_ids'):
        base = (*base, 'command_undead')
    if unit.concentrating_ability == 'expeditious_retreat':
        base = (*base, 'expeditious_dash')
    if unit.concentrating_ability == 'heat_metal':
        base = (*base, 'heat_metal_burn')
    if 'jump' in unit.conditions:
        base = (*base, 'jump_leap')
    if unit.concentrating_ability == 'levitate':
        base = (*base, 'levitate_altitude')
    if unit.feature_uses.get('goodberries', 0) > 0:
        base = (*base, 'eat_goodberry')
    if unit.familiar_state.get('active') and unit.familiar_state.get('dismissed'):
        base = (*base, 'familiar_reappear')
    if unit.concentrating_ability == 'call_lightning':
        base = (*base, 'call_lightning_bolt')
    if unit.concentrating_ability == 'vampiric_touch':
        base = (*base, 'vampiric_touch_strike')
    if unit.concentrating_ability == 'sunbeam':
        base = (*base, 'sunbeam_bolt')
    if unit.concentrating_ability == 'eyebite':
        base = (*base, 'eyebite_gaze')
    if unit.concentrating_ability == 'dispel_evil_and_good':
        base = (*base, 'dispel_break_enchantment', 'dispel_dismissal')
    if unit.concentrating_ability == 'telekinesis':
        base = (*base, 'telekinesis_exert')
    if unit.concentrating_ability == 'tree_stride':
        base = (*base, 'tree_stride_step')
    if unit.concentrating_ability == 'animate_objects':
        base = (*base, 'command_animated_object')
    if 'black_tentacles' in unit.conditions:
        base = (*base, 'black_tentacles_escape')
    if 'irresistible_dance' in unit.conditions:
        base = (*base, 'irresistible_dance_collect')
    if unit.spell_modifiers.get('freezing_sphere_globe'):
        base = (*base, 'freezing_sphere_hurl')
    if unit.spell_modifiers.get('dragon_meta'):
        base = (*base, 'dragon_rend', 'dragon_breath')
    if unit.spell_modifiers.get('animated_meta'):
        base = (*base, 'animated_object_slam')
    if unit.concentrating_ability == 'hex' and not unit.concentration_target_ids:
        base = (*base, 'transfer_hex')
    from srd.spells_l4_l6 import dynamic_followups as _l4_l6_dynamic_followups
    extra_l4_l6 = _l4_l6_dynamic_followups(unit)
    if extra_l4_l6:
        base = (*base, *extra_l4_l6)
    from srd.spells_l7_l9 import dynamic_followups as _l7_l9_dynamic_followups
    extra_l7_l9 = _l7_l9_dynamic_followups(unit)
    if extra_l7_l9:
        base = (*base, *extra_l7_l9)
    from srd.c5_scrolls import unit_scrolls
    if unit_scrolls(unit):
        base = (*base, 'cast_scroll')
    return tuple(dict.fromkeys(base))


def magic_missile_max_targets(unit: Unit) -> int:
    """Spell Descriptions → Magic Missile. Sandbox is one creature unless split is on."""
    if unit.magic_missile_split:
        return MAGIC_MISSILE_MAX_TARGETS
    return 1


def ability_hud_description(unit: Unit, ability: AbilityDef) -> str:
    """Paint the already effective backend definition, without catalog mutation.

    Named spell higher-slot entries and Cantrip Upgrade, SRD_CC_v5.2.pdf.
    Python/UI copy authored by root; separate text/mechanics review recorded.
    """
    import re
    from srd.c5_cantrips import damage_count
    count = damage_count(ability.id, unit.class_level, 1)
    description = ability.description
    if count != 1:
        description = re.sub(r'\b1d(\d+)\b', lambda m: f'{count}d{m[1]}', description, count=1)
    rank, reach = ability.slot_level, ability.range_feet
    cost = {'action': 'Magic action', 'bonus': 'Bonus Action',
            'reaction': 'Reaction', 'free': 'Free'}[ability.cost]
    reach_text = 'Touch' if ability.touch else f'{reach} ft'

    def duration(rounds):
        for scale, noun in ((600, 'hour'), (10, 'minute')):
            if rounds >= scale and rounds % scale == 0:
                amount = rounds // scale
                return f'{amount} {noun}' + ('s' if amount != 1 else '')
        return f'{rounds} round' + ('s' if rounds != 1 else '')

    def finish(text):
        if ability.kind not in {'spell', 'cantrip'}:
            return text
        # Only the leading payment and the catalog's range token are replaced.
        # A damage rider's 10 ft or a spell area's size is not casting range.
        text = re.sub(r'^(?:Magic action|Action|Bonus Action|Reaction|Free)\.\s*',
                      '', text, count=1, flags=re.I)
        base = ABILITIES[ability.id]
        if base.touch:
            text = re.sub(r'\bTouch\b', reach_text, text, count=1)
        elif reach != base.range_feet:
            text = re.sub(rf'\b{base.range_feet} ft\b', f'{reach} ft', text, count=1)
        if base.duration_rounds and ability.duration_rounds != base.duration_rounds:
            text = text.replace(duration(base.duration_rounds), duration(ability.duration_rounds), 1)
        return f'{cost}. {text}'

    if ability.id == 'sorcerous_burst':
        cap = max(0, spellcasting_modifier(unit))
        return (f'{cost}. {reach} ft. Ranged spell attack. On a hit, deal {count}d8 of '
                'your choice: Acid, Cold, Fire, Lightning, Poison, Psychic or Thunder. '
                f'Each 8 can add another d8, at most {cap} extra dice per cast. '
                'Skip on an extra die keeps rolled damage; Skip on the type choice cancels the cast.')
    if ability.id == 'magic_missile':
        count = 2 + rank
        allocation = f'Split among up to {count} creatures.' if unit.magic_missile_split else 'All darts hit one creature.'
        return f'{cost}. {reach} ft. {count} darts, 1d4+1 Force each. Automatic hit. {allocation}'
    if ability.id == 'guiding_bolt':
        return finish(description.replace('4d6', f'{3 + rank}d6'))
    if ability.id in {'cure_wounds', 'healing_word'}:
        die = 8 if ability.id == 'cure_wounds' else 4
        description = description.replace(f'2d{die}', f'{2 * rank}d{die}')
        from srd.feature_rules import disciple_healing
        bonus = disciple_healing(unit, ability)
        if bonus:
            description += f' Disciple of Life adds {bonus} HP.'
        return finish(description)
    if ability.id == 'mass_healing_word':
        from srd.feature_rules import disciple_healing
        extra = disciple_healing(unit, ability)
        life = f' Disciple of Life adds {extra} HP.' if extra else ''
        return (f'{cost}. Choose up to six creatures you can see within {reach} ft. '
                f'Each regains {rank - 1}d4 plus your spellcasting modifier Hit Points.'
                + life)
    if ability.id == 'scorching_ray':
        return f'{cost}. {reach} ft. {rank + 1} ranged spell attacks, 2d6 Fire each.'
    if ability.id == 'acid_arrow':
        return (f'{cost}. {reach} ft. Ranged spell attack: {rank + 2}d4 Acid on a hit, '
                f'then {rank}d4 at the end of the target\'s next turn. Miss: half initial damage only.')
    if ability.id == 'spiritual_weapon':
        origin = ('Choose a target within 5 ft of the existing weapon. '
                  if unit.concentrating_ability == 'spiritual_weapon'
                  else f'Create a weapon within {reach} ft. ')
        return (f'{cost}. {origin}Melee spell attack: {rank - 1}d8 Force '
                'plus your spellcasting modifier. Concentration. '
                'Later activations use this casting without another spell slot.')
    if ability.id == 'flame_blade_attack':
        source = unit.spell_modifiers.get('flame_blade', {})
        rank = source.get('effective_rank', 2)
        kind = source.get('damage_type', 'fire').title()
        return finish(description.replace('3d6', f'{1 + rank}d6').replace('Fire', kind))
    if ability.id == 'aid':
        return (f'{cost}. {reach} ft. Choose up to three living creatures. '
                f'HP maximum and current HP increase by {5 * (rank - 1)} for '
                f'{duration(ability.duration_rounds)}. Overlapping benefits do not add.')
    if ability.id in {'burning_hands', 'dissonant_whispers'}:
        description = description.replace('3d6', f'{2 + rank}d6')
    if ability.id in {'thunderwave', 'shatter'}:
        description = re.sub(r'\b[23]d8\b', f'{1 + rank}d8', description, count=1)
    if ability.id in {'burning_hands', 'thunderwave'}:
        description = re.sub(r'\s*\+1d\d with a level-2 slot\.', '', description)
    if ability.id == 'bless':
        return (f'{cost}. {reach} ft. Choose up to {ability.max_targets} creatures. '
                'Add 1d4 to their attack rolls and saving throws. Concentration.')
    if ability.id == 'command':
        return (f'{cost}. {reach} ft. Choose up to {ability.max_targets} visible creatures. '
                'Wisdom save or obey Approach, Drop, Flee, Grovel or Halt on their next turn.')
    if ability.id in {'charm_person', 'animal_friendship'}:
        noun = 'Humanoids' if ability.id == 'charm_person' else 'Beasts'
        friendly = ' and Friendly to you' if ability.id == 'charm_person' else ''
        return (f'{cost}. {reach} ft. Choose up to {ability.max_targets} {noun} you can see. '
                f'Wisdom save or Charmed{friendly} for {duration(ability.duration_rounds)}. '
                'Damage from you or your allies ends the effect.')
    if ability.id == 'blindness_deafness':
        return (f'{cost}. {reach} ft. Choose up to {ability.max_targets} creatures, '
                'then Blinded or Deafened. Constitution save; repeat at each turn end.')
    if ability.id == 'hold_person':
        return (f'{cost}. {reach} ft. Choose up to {ability.max_targets} Humanoids. '
                'Wisdom save or Paralyzed. Concentration.')
    if ability.id == 'invisibility':
        return (f'{cost}. {reach_text}. Choose up to {ability.max_targets} creatures. '
                'Invisible until an attack roll, damage dealt or spell cast. '
                f'Concentration, up to {duration(ability.duration_rounds)}.')
    if ability.id == 'spare_the_dying':
        return (f'{cost}. {reach} ft. Stabilize a dying creature without restoring HP '
                'or reviving a dead creature.')
    return finish(description)


def get_ability(ability_id: str) -> AbilityDef:
    ability = ABILITIES.get(ability_id)
    if ability is None:
        raise ValueError("That ability is not available")
    return ability


def is_weapon_attack(unit: Unit) -> bool:
    return bool(unit.attack_name) and unit.attack_kind in (
        "melee",
        "ranged_weapon",
    )


def spellcasting_modifier(unit: Unit, spell: str | None = None) -> int:
    key = unit.spellcasting_ability
    if spell:
        from srd.magic_initiate import ability_for_spell
        mi_key = ability_for_spell(unit, spell)
        if mi_key:
            key = mi_key
        else:
            from srd.c5_species import species_ability_for_spell
            sp_key = species_ability_for_spell(unit, spell)
            if sp_key:
                key = sp_key
    if key == "wisdom":
        return ability_modifier(unit.wisdom)
    if key == "intelligence":
        return ability_modifier(unit.intelligence)
    if key == "charisma":
        return ability_modifier(unit.charisma)
    return 0


def unit_spell_save_dc(unit: Unit, spell: str | None = None) -> int:
    if spell:
        from srd.c5_scrolls import active_scroll_override
        scroll_meta = active_scroll_override(unit, spell)
        if scroll_meta is not None:
            return int(scroll_meta["dc"])
    dc = spell_save_dc(unit.proficiency_bonus, spellcasting_modifier(unit, spell))
    from srd.metamagic import sorcerer_spell
    if "innate_sorcery" in unit.conditions and sorcerer_spell(unit, spell):
        dc += 1
    from srd.magic_items import unit_magic_meta
    dc += int(unit_magic_meta(unit).get("spell_save_dc_bonus", 0))
    return dc


def unit_spell_attack_bonus(unit: Unit, spell: str | None = None) -> int:
    """Spells → Attack Rolls, rules/SRD_CC_v5.2.1.pdf."""
    if spell:
        from srd.c5_scrolls import active_scroll_override
        scroll_meta = active_scroll_override(unit, spell)
        if scroll_meta is not None:
            return int(scroll_meta["attack_bonus"])
    from srd.magic_items import unit_magic_meta
    return spellcasting_modifier(unit, spell) + unit.proficiency_bonus + int(unit_magic_meta(unit).get("spell_attack_bonus", 0))


def slot_detail(unit: Unit, ability: AbilityDef) -> str | None:
    from srd.metamagic import source_activation
    if source_activation(unit, ability):
        if ability.id == 'jump_leap':
            return 'Free · Jump · 10 ft movement'
        cost = 'Free' if ability.cost == 'free' else ('Bonus Action' if ability.cost == 'bonus' else 'Magic action')
        return f'{cost} · Existing casting · No spell slot'
    if ability.id == 'rage':
        left = unit.feature_uses.get('rage', 0)
        noun = 'use' if left == 1 else 'uses'
        return f"Bonus Action · {left} {noun} left"
    if ability.id == "action_surge":
        left = unit.feature_uses.get("action_surge", 0)
        noun = "use" if left == 1 else "uses"
        return f"Free · {left} {noun} left"
    if ability.id == "cunning_action":
        return "Bonus Action · Dash"
    if ability.id == "cunning_action_disengage":
        return "Bonus Action · Disengage"
    if ability.id == "merge_with_shadows":
        return "Invisible in Dim Light or Darkness"
    if ability.id == "blink_steps":
        return "Free · Teleport 30 ft after Attack or Magic"
    if ability.id == "potion_healing":
        left = unit.feature_uses.get("potion_healing", 0)
        noun = "vial" if left == 1 else "vials"
        return f"Bonus Action · {left} {noun} left"
    from srd.item_abilities import item_ability_detail
    item_det = item_ability_detail(unit, ability)
    if item_det is not None:
        return item_det
    if ability.id in {"alchemists_fire", "oil_flask"}:
        left = unit.feature_uses.get(ability.id, 0)
        noun = "flask" if left == 1 else "flasks"
        return f"Attack · {left} {noun} left"
    if ability.resource == "wand_charges":
        left = unit.feature_uses.get("wand_charges", 0)
        noun = "charge" if left == 1 else "charges"
        cost = 'Bonus Action' if ability.cost == 'bonus' else 'Action'
        return f"{cost} · Spend {ability.resource_cost} · {left} {noun} left"
    if ability.id == "lay_on_hands":
        pool = unit.feature_uses.get("lay_on_hands", 0)
        return f"Bonus Action · {pool} HP left"
    if ability.id == "second_wind":
        left = unit.feature_uses.get("second_wind", 0)
        noun = "use" if left == 1 else "uses"
        return f"Bonus Action · {left} {noun} left"
    if ability.id == "innate_sorcery":
        left = unit.feature_uses.get("innate_sorcery", 0)
        noun = "use" if left == 1 else "uses"
        return f"Bonus Action · {left} {noun} left"
    if ability.id == "bardic_inspiration":
        left = unit.feature_uses.get("bardic", 0)
        noun = "use" if left == 1 else "uses"
        return f"Bonus Action · {left} {noun} left"
    if ability.id == "hunters_mark":
        if unit.concentrating_ability == "hunters_mark" and not unit.concentration_target_ids:
            return "Bonus Action · Move mark · No spell slot"
        free = unit.feature_uses.get("hunters_mark_free", 0)
        slots = unit.spell_slots_1
        bits: list[str] = []
        if free:
            bits.append(f"{free} free")
        noun = "slot" if slots == 1 else "slots"
        bits.append(f"{slots} 1st-level {noun} left")
        return "Bonus Action · " + " · ".join(bits)
    if ability.resource == "channel_divinity":
        left = unit.feature_uses.get("channel_divinity", 0)
        noun = "use" if left == 1 else "uses"
        economy = 'Bonus Action' if ability.cost == 'bonus' else 'Magic action'
        return f"{economy} · {left} Channel {noun} left"
    if ability.id in {
        "font_convert_slot",
        "font_create_slot",
        "metamagic_empowered",
        "metamagic_quickened",
    }:
        left = unit.feature_uses.get("sorcery_points", 0)
        noun = "point" if left == 1 else "points"
        return f"{left} Sorcery {noun}"
    if ability.resource == "wild_shape":
        left = unit.feature_uses.get("wild_shape", 0)
        noun = "use" if left == 1 else "uses"
        economy = "Magic action" if ability.cost == "action" else "Bonus Action"
        return f"{economy} · {left} {noun} left"
    if ability.id == "wild_companion":
        ws = unit.feature_uses.get("wild_shape", 0)
        slots = sum(getattr(unit, f"spell_slots_{r}", 0) for r in range(1, 10))
        return f"Magic action · {ws} Wild Shape · {slots} slots"
    if ability.id == "eat_goodberry":
        left = unit.feature_uses.get("goodberries", 0)
        if left > 0:
            noun = "berry" if left == 1 else "berries"
            return f"Bonus Action · {left} {noun} left"
        return "Bonus Action · From adjacent ally"
    if ability.id == "divine_smite":
        free = unit.feature_uses.get("divine_smite_free", 0)
        slots = unit.spell_slots_1
        bits = []
        if free:
            bits.append(f"{free} free")
        noun = "slot" if slots == 1 else "slots"
        bits.append(f"{slots} 1st-level {noun} left")
        return "Bonus Action · " + " · ".join(bits)
    if ability.resource == "focus_points":
        left = unit.feature_uses.get("focus_points", 0)
        noun = "Focus Point" if left == 1 else "Focus Points"
        return f"Bonus Action · {left} {noun}"
    if ability.id in {"patient_defense", "step_of_the_wind"}:
        left = unit.feature_uses.get("focus_points", 0)
        return f"0–1 FP · {left} Focus left"
    if ability.id == "cast_scroll":
        from srd.c5_scrolls import unit_scrolls
        total = sum(unit_scrolls(unit).values())
        noun = "scroll" if total == 1 else "scrolls"
        return f"{total} {noun} carried"
    if ability.resource in {
        "breath_weapon", "draconic_flight", "stonecunning", "giant_ancestry",
        "large_form", "adrenaline_rush", "wholeness_of_body", "uncanny_metabolism",
        "magical_cunning",
    }:
        left = unit.feature_uses.get(ability.resource, 0)
        noun = "use" if left == 1 else "uses"
        econ = {"action": "Action", "bonus": "Bonus Action", "free": "Free"}.get(ability.cost, "Action")
        return f"{econ} · {left} {noun} left"
    if ability.slot_level <= 0:
        if ability.cost == "bonus":
            return "Bonus Action"
        return None
    from srd.c5_species import species_free_cast_available
    from srd.c5_warlock import warlock_free_cast_available
    from srd.c5_scrolls import active_scroll_override
    if active_scroll_override(unit, ability.id) is not None:
        return "Spell Scroll (no slot)"
    if (ability.paid_slot_level is None or ability.paid_slot_level == ability.slot_level) and (
        species_free_cast_available(unit, ability.id) or warlock_free_cast_available(unit, ability.id)
    ):
        cost = "Bonus Action · " if ability.cost == "bonus" else ""
        return f"{cost}Free cast (no slot)"
    paid = ability.paid_slot_level if ability.paid_slot_level is not None else ability.slot_level
    if paid >= 2:
        left = getattr(unit, f'spell_slots_{paid}', 0)
        noun = "slot" if left == 1 else "slots"
        cost = "Bonus Action · " if ability.cost == "bonus" else ""
        ordinal = {2: '2nd', 3: '3rd', 4: '4th', 5: '5th', 6: '6th'}.get(paid, f'{paid}th')
        return f"{cost}{left} {ordinal}-level {noun} left"
    from srd.magic_initiate import free_use_key_for_spell
    mi_key = free_use_key_for_spell(unit, ability.id)
    if mi_key is not None:
        free = unit.feature_uses.get(mi_key, 0)
        cost = "Bonus Action · " if ability.cost == "bonus" else ""
        bits: list[str] = []
        if free > 0:
            bits.append("1 free (Long Rest)")
        elif not any(getattr(unit, f'spell_slots_{r}_max', 0) for r in range(1, 10)):
            bits.append("Free cast used (Long Rest)")
        if unit.spell_slots_1_max > 0 or unit.spell_slots_1 > 0:
            noun = "slot" if unit.spell_slots_1 == 1 else "slots"
            bits.append(f"{unit.spell_slots_1} 1st-level {noun} left")
        return cost + " · ".join(bits)
    left = unit.spell_slots_1
    noun = "slot" if left == 1 else "slots"
    cost = "Bonus Action · " if ability.cost == "bonus" else ""
    return f"{cost}{left} 1st-level {noun} left"


def _living_combatant(unit: Unit) -> bool:
    return (
        unit.controller in ("player", "ai")
        and not unit.surrendered
        and unit.controller != "scenery"
    )


def _in_range(caster: Unit, target: Unit, ability: AbilityDef, *, botanical_context=None) -> bool:
    if botanical_context is not None:
        from adventure.botanical_flight_reach import footprint_distance_feet
        return footprint_distance_feet(botanical_context.geometry, caster, target) <= ability.range_feet
    caster_cells = caster.occupied_cells() if (caster.footprint_w > 1 or caster.footprint_h > 1) else ((caster.position.x, caster.position.y),)
    target_cells = target.occupied_cells() if (target.footprint_w > 1 or target.footprint_h > 1) else ((target.position.x, target.position.y),)
    if ability.touch:
        if target.id == caster.id:
            return True
        if {'wind_walk', 'wind_walk_descent'}.intersection([*caster.conditions, *target.conditions]) and abs(
                caster.flight_altitude_feet - target.flight_altitude_feet) > 5:
            return False
        return min(chebyshev_distance(a, b) for a in caster_cells for b in target_cells) == 1
    if target.id == caster.id:
        return True
    if abs(caster.flight_altitude_feet - target.flight_altitude_feet) > ability.range_feet:
        return False
    dist = min(math.hypot(b[0] - a[0], b[1] - a[1]) for a in caster_cells for b in target_cells)
    if dist < 1.0 - 1e-9:
        return False
    eff_range = ability.range_feet
    if ability.id == "eldritch_blast":
        from srd.c5_warlock import eldritch_blast_range_feet
        eff_range = eldritch_blast_range_feet(caster)
    from srd.c5_tier4 import druid_cantrip_range_bonus
    eff_range += druid_cantrip_range_bonus(caster, ability)
    return dist <= range_squares(eff_range) + 1e-9


def _has_path(
    caster: Unit,
    target: Unit,
    units: Iterable[Unit],
    ability: AbilityDef,
    *, botanical_context=None,
) -> bool:
    from los import cover_between
    if botanical_context is not None:
        from adventure.botanical_sight import clear_path
        return clear_path(botanical_context, caster, target, list(units))
    if cover_between(caster, target, units) == 'total':
        return False
    if not ability.requires_los:
        return True
    if target.id == caster.id:
        return True
    origin = (caster.position.x, caster.position.y)
    dest = (target.position.x, target.position.y)
    return has_los(
        origin,
        dest,
        occluder_cells(units, caster.id, target.id),
    )


def _matches_filter(caster: Unit, target: Unit, ability: AbilityDef) -> bool:
    # Fire Bolt p132 permits objects; other creature-only filters stay intact.
    if (ability.id == 'fire_bolt' and target.kind == 'monster_web'
            and target.controller == 'scenery' and target.creature_type == 'object'
            and target.object_damageable and target.hp > 0):
        return True
    if not _living_combatant(target):
        return False
    from srd.spells_l4_l6.magic_jar import soul_only
    if soul_only(target) and target.id != caster.id and ability.id != "dispel_magic":
        return False  # Magic Jar p. 146: only a container is there, with no body to affect.
    if ability.target_filter == "none":
        return False
    if ability.target_filter == "empty_tile":
        return False
    if ability.target_filter == "self":
        return target.id == caster.id
    if ability.target_filter == "hostile":
        if target.id == caster.id or target.controller == caster.controller:
            return False
        if target.hp > 0:
            return True
        from srd.creatures_borders import is_regenerating_at_zero
        return is_regenerating_at_zero(target)
    if ability.target_filter == "ally_or_self":
        return target.controller == caster.controller
    if ability.target_filter == "ally":
        return (
            target.controller == caster.controller and target.id != caster.id
        )
    if ability.target_filter == "creature":
        return target.id != caster.id or True
    return False


def legal_targets(
    caster: Unit,
    ability: AbilityDef,
    units: Iterable[Unit],
    *, botanical_context=None,
) -> list[Unit]:
    from srd.metamagic import effective
    ability = effective(caster, ability)
    from srd.c5_tier4 import druid_cantrip_range_bonus
    extra_range = druid_cantrip_range_bonus(caster, ability)
    if extra_range:
        ability = replace(ability, range_feet=ability.range_feet + extra_range)
    if ability.id == "true_strike":
        if caster.dropped_weapon or not caster.attack_name or caster.attack_name == "Unarmed Strike":
            return []
        ability = replace(ability, range_feet=max(5, caster.range_feet or 5))
    if ability.target_filter == "none" or ability.target_filter == "empty_tile":
        return []
    if ability.id in {
        "searing_smite",
        "ensnaring_strike",
        "divine_smite",
        "shining_smite",
    }:
        hit_id = caster.last_weapon_hit_id
        if not hit_id:
            return []
        roster = list(units)
        found = [item for item in roster if item.id == hit_id]
        found.sort(key=lambda item: item.id)
        return found
    found: list[Unit] = []
    roster = list(units)
    for target in roster:
        if target.dead:
            continue
        if (ability.id.startswith('divine_spark') or ability.id == 'compulsion') and target.id == caster.id:
            continue
        from srd.w4_wards import effective_creature_type
        if ability.id == 'turn_undead' and (effective_creature_type(target) != 'undead' or target.hp <= 0):
            continue
        if ability.id == 'bardic_inspiration':
            if target.id == caster.id or 'bardic_inspiration' in target.conditions:
                continue
            can_see = observer_can_see(target, caster, roster, botanical_context=botanical_context) and _has_path(caster, target, roster, ability, botanical_context=botanical_context)
            can_hear = 'deafened' not in target.conditions and 'silenced' not in caster.conditions and 'silenced' not in target.conditions
            if not can_hear and 'silenced' not in caster.conditions and target.concentrating_ability == 'mislead':
                from srd.spells_l4_l6.mislead import hears_through_double
                can_hear = hears_through_double(target, roster)
            if not (can_see or can_hear):
                continue
        if ability.id == 'release_grapple' and not any(e['spell'] == 'grapple' and e['source'] == caster.id for e in target.status_sources):
            continue
        if ability.id in {'stabilize', 'spare_the_dying'} and (target.hp > 0 or target.stable):
            continue
        if ability.id not in {'stabilize', 'spare_the_dying', 'release_grapple', 'grapple',
                'poison_spray', 'ray_of_frost', 'chill_touch', 'ray_of_sickness',
                'inflict_wounds', 'chromatic_orb'} and ability.id in STATUS_SPELLS | CONTEXT_ACTIONS and target.hp <= 0:
            continue
        if ability.id == 'grapple':
            from srd.grapple import can_grapple
            if not can_grapple(caster, target, roster):
                continue
        if ability.id == "wake" and not any(e["spell"] == "sleep" for e in target.status_sources):
            continue
        if ability.id == "free_restraint" and not any(e["spell"] == "ensnaring_strike" for e in target.status_sources):
            continue
        if charmed_by(caster, target) and (ability.target_filter == "hostile" or ability.id in {"blindness_deafness", "charm_person", 'animal_friendship', 'inflict_wounds'}):
            continue
        if not _matches_filter(caster, target, ability):
            continue
        from srd.wave_d2 import familiar_can_deliver_touch
        delivered_by_familiar = (
            ability.touch
            and ability.kind in {"spell", "cantrip"}
            and not _in_range(caster, target, ability, botanical_context=botanical_context)
            and familiar_can_deliver_touch(caster, target, roster) is not None
        )
        if not delivered_by_familiar and not _in_range(caster, target, ability, botanical_context=botanical_context):
            continue
        if not delivered_by_familiar and ability.id != "bardic_inspiration" and not _has_path(caster, target, roster, ability, botanical_context=botanical_context):
            continue
        if ability.requires_seen and not delivered_by_familiar and not observer_can_see(caster, target, roster, botanical_context=botanical_context):
            continue
        found.append(target)
    from srd.w4_wards import effective_creature_type
    if ability.id in {"hold_person", "charm_person", "dominate_person"}:
        found = [item for item in found if effective_creature_type(item) == "humanoid"]
    if ability.id == "magic_jar_possess":
        from srd.spells_l4_l6.magic_jar import possess_block
        found = [item for item in found if possess_block(caster, item, -1, units=roster) is None]
    if ability.id == "modify_memory":
        # "You attempt to reshape another creature's memories" (Modify Memory).
        found = [item for item in found if item.id != caster.id]
    if ability.id in {'animal_friendship', 'dominate_beast'}:
        found = [item for item in found if effective_creature_type(item) == 'beast']
    if ability.id == 'heat_metal':
        from srd.wave_d import metal_options_for
        found = [item for item in found if metal_options_for(item)]
    if ability.id == 'suggestion':
        if 'silenced' in caster.conditions:
            found = []
        else:
            found = [
                item for item in found
                if 'deafened' not in item.conditions and 'silenced' not in item.conditions
            ]
    if (
        ability.id == "spiritual_weapon"
        and caster.concentrating_ability == "spiritual_weapon"
        and caster.spiritual_weapon_x is not None
        and caster.spiritual_weapon_y is not None
    ):
        # Spiritual Weapon p165, rules/SRD_CC_v5.2.pdf: move up to 20 ft (4 squares)
        # and attack a creature within 5 ft (1 square) of the force.
        origin = (caster.spiritual_weapon_x, caster.spiritual_weapon_y)
        found = [
            item
            for item in found
            if chebyshev_distance(origin, (item.position.x, item.position.y)) <= 5
        ]
    if ability.id == "eyebite_gaze":
        immune = set((caster.spell_modifiers.get("eyebite") or {}).get("immune_ids", []))
        if immune:
            found = [item for item in found if item.id not in immune]
    found.sort(key=lambda item: item.id)
    return found


def is_magic_action(ability: AbilityDef) -> bool:
    """Playing the Game → Magic action. Spells, cantrips, and spell-casting items."""
    if ability.kind in {"spell", "cantrip"} or ability.resource == "wand_charges":
        return True
    return ability.id in {
        "wand_magic_missiles",
        "divine_spark_heal",
        "divine_spark_harm",
        "divine_spark_necrotic",
        "turn_undead",
        "preserve_life",
        "flame_blade_attack",
        'exhale_dragon_breath',
        'alter_self_change',
        'move_moonbeam',
        'levitate_altitude',
        'lands_aid',
        'wild_companion',
        'familiar_dismiss',
        'familiar_reappear',
        'eyebite_gaze',
        'cast_scroll',
        'magical_cunning',
    }


def is_ranged_ability(ability: AbilityDef) -> bool:
    return ability.delivery == "projectile" and not ability.touch


def ability_has_ranged_disadvantage(
    caster: Unit,
    ability: AbilityDef,
    units: Iterable[Unit],
    *, botanical_context=None,
) -> bool:
    if ability.id == "magic_missile" or ability.resource == "wand_charges":
        return False
    if not is_ranged_ability(ability):
        return False
    return has_ranged_disadvantage(caster, units, attack_kind="ranged_spell", botanical_context=botanical_context)


ARMORED_KITS = {
    "fighter",
    "paladin",
    "cleric",
    "druid",
    "ranger",
    "rogue",
    "bard",
}
HEAL_IDS = {
    "mass_healing_word",
    "cure_wounds",
    "healing_word",
    "second_wind",
    "lay_on_hands",
    "potion_healing",
    "divine_spark_heal",
}


def _wearing_armor(unit: Unit) -> bool:
    return kit_of_kind(unit.kind, unit.class_kit) in ARMORED_KITS


def enablement(
    caster: Unit,
    ability: AbilityDef,
    units: Iterable[Unit],
    *, attack_remaining: bool = False, beneficial_shift: bool = False,
    spell_slot_cast_used: bool = False, botanical_context=None,
) -> tuple[bool, str | None, str | None]:
    """Return (enabled, reason, detail). Reason is English when disabled."""
    from srd.metamagic import effective, reason as metamagic_reason
    from srd.metamagic import source_activation
    retained = source_activation(caster, ability)
    if not retained:
        ability = effective(caster, ability)
    detail = slot_detail(caster, ability)
    failure = None if retained else metamagic_reason(caster, ability)
    if failure:
        return False, failure, detail
    if ability.id == 'end_sacred_weapon' and not caster.sacred_weapon:
        return False, 'No weapon is imbued.', detail
    if ability.id.startswith('metamagic_') and ability.id.split('metamagic_', 1)[1] not in caster.metamagic_choices:
        if caster.metamagic_choices:
            return False, 'Choose this Metamagic at advancement first.', detail
    if ability.id.startswith('font_convert_slot'):
        rank = {'font_convert_slot': 1, 'font_convert_slot_2': 2,
                'font_convert_slot_3': 3, 'font_convert_slot_4': 4,
                'font_convert_slot_5': 5, 'font_convert_slot_6': 6,
                'font_convert_slot_7': 7, 'font_convert_slot_8': 8,
                'font_convert_slot_9': 9}.get(ability.id)
        min_level = {1: 2, 2: 3, 3: 5, 4: 7, 5: 9, 6: 11, 7: 13, 8: 15, 9: 17}.get(rank, 99)
        if rank is None or caster.class_level < min_level:
            return False, 'That Font slot level is unavailable.', detail
        if caster.feature_uses.get('sorcery_points', 0) >= caster.class_level:
            return False, 'Already at your Sorcery Point maximum.', detail
        if getattr(caster, f'spell_slots_{rank}', 0) <= 0:
            return False, 'No slot of that level remains.', detail
    if ability.id.startswith('font_create_slot'):
        rank = {'font_create_slot': 1, 'font_create_slot_2': 2,
                'font_create_slot_3': 3, 'font_create_slot_4': 4,
                'font_create_slot_5': 5}.get(ability.id)
        min_level = {1: 2, 2: 3, 3: 5, 4: 7, 5: 9}.get(rank, 99)
        if rank is None or caster.class_level < min_level:
            return False, 'That Font slot level is unavailable.', detail
        from srd.c5_selected_spells import font_cost
        cost = font_cost(rank)
        if caster.feature_uses.get('sorcery_points', 0) < cost:
            return False, f'Need {cost} Sorcery Points.', detail
    if ability.id == 'steady_aim' and caster.moved_this_turn:
        return False, 'Steady Aim requires that you have not moved this turn.', detail
    if ability.id == 'preserve_life':
        from srd.c1_support import preserve_recipients
        if not preserve_recipients(caster, list(units)):
            return False, 'No creature below half maximum HP within 30 feet can regain HP.', detail
    if ability.id == 'shield':
        return False, 'Offered as a Reaction when an attack hits you or Magic Missile targets you.', detail
    if ability.id == 'counterspell':
        return False, 'Offered as a Reaction when a seen enemy within 60 ft casts a spell.', detail
    if ability.id == 'font_of_inspiration':
        from srd.c5_classes import font_of_inspiration_reason
        reason = font_of_inspiration_reason(caster)
        if reason is not None:
            return False, reason, detail
    if ability.id == 'wild_resurgence_shape':
        from srd.c5_classes import wild_resurgence_shape_reason
        reason = wild_resurgence_shape_reason(caster, used_this_turn='wild_resurgence_shape' in caster.mastery_used)
        if reason is not None:
            return False, reason, detail
    if ability.id == 'wild_resurgence_slot':
        from srd.c5_classes import wild_resurgence_slot_reason
        reason = wild_resurgence_slot_reason(caster)
        if reason is not None:
            return False, reason, detail
    if ability.id in {'steed_healing_touch', 'steed_fey_step', 'steed_fell_glare'}:
        if caster.feature_uses.get('steed_bonus', 0) <= 0:
            return False, 'Already used since your last Long Rest.', detail
    if ability.id == 'call_lightning_bolt' and caster.concentrating_ability != 'call_lightning':
        return False, 'Call Lightning is not active.', detail
    if ability.id == 'vampiric_touch_strike' and caster.concentrating_ability != 'vampiric_touch':
        return False, 'Vampiric Touch is not active.', detail
    if ability.id == 'eyebite_gaze' and caster.concentrating_ability != 'eyebite':
        return False, 'Eyebite is not active.', detail
    if ability.id == 'shake_awake':
        entranced = [
            target for target in legal_targets(caster, ability, units)
            if {'hypnotic_pattern', 'eyebite_asleep'} & set(target.conditions)
        ]
        if not entranced:
            return False, 'No adjacent ally is held by Hypnotic Pattern or asleep from Eyebite.', detail
    if ability.id == 'feather_fall':
        from srd.wave_d2 import FEATHER_FALL_COMBAT_REASON
        return False, FEATHER_FALL_COMBAT_REASON, detail
    if ability.id == 'find_familiar':
        from srd.wave_d2 import FIND_FAMILIAR_COMBAT_REASON
        return False, FIND_FAMILIAR_COMBAT_REASON, detail
    if ability.id == 'arcane_recovery':
        return False, 'Choose Arcane Recovery after a Short Rest.', detail
    if ability.id == 'prayer_of_healing':
        from srd.wave_d import PRAYER_OF_HEALING_COMBAT_REASON
        return False, PRAYER_OF_HEALING_COMBAT_REASON, detail
    if ability.id == "programmed_illusion" and "jade_dust" not in caster.spell_modifiers:
        return False, "Buy reusable jade dust during exploration (25 gp).", detail
    if ability.id == "secret_chest":
        from srd.spells_l4_l6.secret_chest import has_valid_components
        if not has_valid_components(caster):
            return (
                False,
                "Acquire a linked 5,000 GP chest and 50 GP Tiny replica during exploration before casting Secret Chest.",
                detail,
            )
    if ability.disabled_reason:
        return False, ability.disabled_reason, detail
    from srd.item_abilities import item_ability_enablement_reason
    item_reason = item_ability_enablement_reason(caster, ability, list(units))
    if item_reason is not None:
        return False, item_reason, detail
    if ability.id in {'alter_self_change', 'alter_self_strike'}:
        from srd.focused_spells import mode, natural_profile
        if not mode(caster) or ability.id == 'alter_self_strike' and not natural_profile(caster):
            return False, 'The required Alter Self form is not active.', detail
    if caster.command_turn:
        return False, 'Command controls this turn.', detail
    if caster.hp <= 0:
        return False, "Downed creatures cannot act.", detail
    if ability.id == 'grapple' and not legal_targets(caster, ability, units):
        return False, 'Requires a free hand and an eligible creature within 5 feet.', detail
    if ability.id == 'toggle_drag':
        from srd.grapple import held_by
        if not held_by(caster, units):
            return False, 'You are not holding a creature.', detail
    if ability.id == 'escape_entangle' and not any(e['spell'] == 'entangle' for e in caster.status_sources):
        return False, 'You are not Restrained by Entangle.', detail
    if ability.id == 'escape_web' and not any(e['spell']=='web' for e in caster.status_sources):
        return False, 'You are not Restrained by Web.', detail
    if ability.id.startswith('escape_grapple_') and not any(e['spell'] == 'grapple' for e in caster.status_sources):
        return False, 'You are not Grappled.', detail
    if ability.id == 'release_grapple' and not legal_targets(caster, ability, units):
        return False, 'You are not holding a creature.', detail
    if ability.id in {"wake", "free_restraint", "stabilize"} and not legal_targets(caster, ability, units):
        return False, "No affected creature within reach.", detail
    if ability.id == "extinguish_burning" and "burning" not in caster.conditions:
        return False, "You are not Burning.", detail
    from srd.mastery import effective_speed
    from srd.wave_c import has_hideous_laughter, is_shillelagh_weapon
    if ability.id == "stand" and has_hideous_laughter(caster):
        return False, "Hideous Laughter prevents standing up from Prone.", detail
    if ability.id == "stand" and ("prone" not in caster.conditions or effective_speed(caster)<=0
            or caster.movement_remaining < effective_speed(caster) / 2):
        return False, "Standing requires half your Speed and freedom to move.", detail
    if ability.id == "shillelagh" and not is_shillelagh_weapon(caster):
        return False, "Requires holding a Club or Quarterstaff.", detail
    if ability.id == "true_strike" and (caster.dropped_weapon or not caster.attack_name or caster.attack_name == "Unarmed Strike"):
        return False, "Requires a held weapon.", detail
    if ability.id == "expeditious_dash" and caster.concentrating_ability != "expeditious_retreat":
        return False, "Expeditious Retreat is not active.", detail
    if ability.id == "heat_metal_burn":
        from srd.wave_d import heat_metal_source_for_caster
        found = heat_metal_source_for_caster(caster, units)
        if found is None:
            return False, "Heat Metal is not active.", detail
        if "heat_metal" in caster.mastery_used:
            return False, "Heat Metal can only be reactivated on later turns.", detail
        target, effect = found
        if chebyshev_distance((caster.position.x, caster.position.y), (target.position.x, target.position.y)) > 12:
            return False, "Heated metal target is beyond 60 feet.", detail
        if effect.get("item_kind") == "weapon" and target.dropped_weapon:
            return False, "Target dropped the heated weapon.", detail
    if ability.id == "jump_leap":
        if "jump" not in caster.conditions:
            return False, "Jump is not active.", detail
        if set(caster.conditions) & {"restrained", "grappled", "paralyzed", "unconscious", "stunned", "petrified"}:
            return False, "Cannot leap while unable to move.", detail
        if "jump_leap" in caster.mastery_used:
            return False, "You have already used Jump leap this turn.", detail
        if caster.movement_remaining < 2.0:
            return False, "Jump leap requires at least 10 feet of remaining movement.", detail
    if ability.id == "levitate_altitude":
        from srd.wave_d import levitate_target_for_caster
        target = levitate_target_for_caster(caster, units)
        if target is None:
            return False, "Levitate is not active.", detail
        if chebyshev_distance((caster.position.x, caster.position.y), (target.position.x, target.position.y)) > 12:
            return False, "Levitated target is beyond 60 feet.", detail
        if target.id == caster.id and "levitate_altitude" in caster.mastery_used:
            return False, "Already adjusted Levitate altitude this turn.", detail
    if ability.id == "retrieve_weapon" and (not caster.dropped_weapon or caster.dropped_weapon_at is not None and
            (caster.dropped_weapon_at.x, caster.dropped_weapon_at.y) != (caster.position.x, caster.position.y)):
        return False, "No dropped weapon at your feet.", detail
    if raging(caster) and (ability.kind in {'spell', 'cantrip'} or ability.resource == 'wand_charges'):
        return False, 'You cannot cast spells while Raging.', detail
    if ability.id in {'rage', 'extend_rage'}:
        from srd.barbarian import incapacitated
        if caster.class_kit != 'barbarian' or incapacitated(caster) or caster.armor_category == 'heavy':
            return False, 'Rage requires a conscious Barbarian without Heavy armor.', detail
        if ability.id == 'rage' and raging(caster):
            return False, 'Already Raging; use Extend Rage.', detail
        if ability.id == 'extend_rage' and not raging(caster):
            return False, 'Rage is not active.', detail
    if ("wild_shape" in caster.conditions or caster.wild_shape_backup) and (
        ability.kind in {"spell", "cantrip"} or ability.resource == "wand_charges"
    ):
        from srd.c5_tier4 import can_cast_in_wild_shape
        if ability.resource == "wand_charges" or not can_cast_in_wild_shape(caster, ability):
            return False, WILD_SHAPE_FORM_REASON, detail
    if ({"befuddled", "befuddlement"} & set(caster.conditions)) and (ability.kind in {"spell", "cantrip"} or is_magic_action(ability)):
        return False, "Befuddlement prevents casting spells or taking the Magic action.", detail
    if "polymorphed" in caster.conditions and (
        ability.kind in {"spell", "cantrip"} or ability.resource == "wand_charges"
    ):
        return False, "You cannot cast spells or use a wand while Polymorphed.", detail
    if ability.id == "wild_companion":
        if "wild_shape" in caster.conditions:
            return False, WILD_SHAPE_FORM_REASON, detail
        from srd.c5_slots import available_ranks
        has_ws = caster.feature_uses.get("wild_shape", 0) > 0
        has_slot = bool(available_ranks(caster, 1, ability_id="find_familiar"))
        if not has_ws and not has_slot:
            return False, "No Wild Shape uses or spell slots remaining.", detail
    if ability.id == "eat_goodberry":
        from srd.wave_d2 import goodberry_source_for
        if goodberry_source_for(caster, units) is None:
            return False, "No Goodberries available within reach.", detail
        if "healing_blocked" in caster.conditions:
            return False, "Chill Touch prevents regaining Hit Points.", detail
        if caster.hp >= caster.hp_max:
            return False, SELF_FULL_HP_REASON, detail
    if ability.id == "familiar_help":
        if caster.summon_kind != "familiar":
            return False, "Only a familiar can use this Help action.", detail
        if not legal_targets(caster, ability, units):
            return False, "No enemy within 5 feet to distract.", detail
    if ability.id == "familiar_dismiss":
        from srd.wave_d2 import active_familiar_of
        if active_familiar_of(caster, units) is None:
            return False, "No active familiar on the battlefield.", detail
    if ability.id == "familiar_reappear":
        if not (caster.familiar_state.get("active") and caster.familiar_state.get("dismissed")):
            return False, "Your familiar is not dismissed.", detail
    if ability.id in {"command_unseen_servant", "unseen_servant_dismiss"}:
        from srd.wave_d2 import active_unseen_servant_of
        if active_unseen_servant_of(caster, units) is None:
            return False, "No active Unseen Servant.", detail
    if ability.id == "wild_shape_end" and "wild_shape" not in caster.conditions:
        return False, "You are not in Wild Shape.", detail
    from srd.wave_b import in_moonbeam
    if ability.id == "wild_shape":
        from srd.wild_shape import known_forms
        if in_moonbeam(caster, units):
            return False, "Moonbeam prevents shape-shifting while inside the beam.", detail
        if not known_forms(caster):
            return False, "You have no known Wild Shape forms.", detail
    from srd.components import component_block_reason
    if not retained:
        comp_reason = component_block_reason(caster, ability, units)
        if comp_reason is not None:
            return False, comp_reason, detail
    if set(caster.conditions) & {"incapacitated", "paralyzed", "hypnotic_pattern", "haste_lethargic"}:
        return False, "You are Incapacitated.", detail
    if "stinking_cloud_poisoned" in caster.conditions and ability.cost in {"action", "bonus"}:
        return False, "Stinking Cloud's nausea prevents taking an Action or Bonus Action this turn.", detail
    if ability.id == "action_surge" and caster.extra_action:
        return False, ALREADY_SURGED_REASON, detail
    quickened = "quickened" in caster.conditions
    if ability.cost == "action":
        if ability.id in {'grapple', 'breath_weapon', 'alchemists_fire', 'oil_flask', 'attack_ice'} and attack_remaining:
            pass  # Attack replacement spends an Attack strike, not another Action.
        elif quickened and ability.id != 'grapple':
            if not caster.bonus_available:
                return False, BONUS_SPENT_REASON, detail
        elif caster.action_available:
            pass
        elif caster.extra_action:
            if is_magic_action(ability):
                return False, ACTION_SURGE_MAGIC_REASON, detail
        else:
            return False, ACTION_SPENT_REASON, detail
    if ability.cost == "bonus" and not caster.bonus_available:
        return False, BONUS_SPENT_REASON, detail
    # Spellcasting → One Spell with a Spell Slot per Turn, p105,
    # rules/SRD_CC_v5.2.pdf. Free casts and retained activations pay no slot.
    from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON, paid_cast_rank
    if spell_slot_cast_used and paid_cast_rank(caster, ability) is not None:
        return False, PAID_SPELL_SLOT_TURN_REASON, detail
    # Quickened Spell has a separate level-1+ casting restriction (Sorcerer p67).
    if ability.id == "metamagic_quickened" and (
        caster.leveled_spell_this_turn or "quickened_used" in caster.conditions
    ):
        return False, LEVELED_SPELL_REASON, detail
    if (
        not retained
        and ability.slot_level >= 1
        and ability.id not in {"font_convert_slot", "font_create_slot"}
        and (
            "quickened_used" in caster.conditions
            or (
                "quickened" in caster.conditions
                and caster.leveled_spell_this_turn
            )
        )
    ):
        return False, LEVELED_SPELL_REASON, detail
    if ability.cost == "free":
        pass
    if ability.resource and ability.id not in {"hunters_mark", "divine_smite"}:
        if caster.feature_uses.get(ability.resource, 0) < ability.resource_cost:
            if ability.resource == "wand_charges":
                return False, f"Need {ability.resource_cost} wand charges.", detail
            if ability.id == "lay_on_hands":
                return False, NO_POOL_REASON, detail
            return False, NO_USES_REASON, detail
    needs_slot = ability.slot_level >= 1
    if (
        ability.id == "hunters_mark"
        and (
            caster.feature_uses.get("hunters_mark_free", 0) > 0
            or (
                caster.concentrating_ability == "hunters_mark"
                and not caster.concentration_target_ids
            )
        )
    ):
        needs_slot = False
    if ability.id == "divine_smite" and caster.feature_uses.get(
        "divine_smite_free", 0
    ) > 0:
        needs_slot = False
    if ability.id == "find_steed" and caster.feature_uses.get(
        "find_steed_free", 0
    ) > 0:
        needs_slot = False
    from srd.magic_initiate import free_cast_available, free_use_key_for_spell
    mi_key = free_use_key_for_spell(caster, ability.id)
    if (
        mi_key is not None
        and (ability.paid_slot_level is None or ability.paid_slot_level == 1)
        and free_cast_available(caster, ability.id)
    ):
        needs_slot = False
    if (
        ability.id == "spiritual_weapon"
        and caster.concentrating_ability == "spiritual_weapon"
    ):
        needs_slot = False
    from srd.c5_species import species_free_cast_available, species_disabled_reason
    from srd.c5_warlock import warlock_free_cast_available, warlock_disabled_reason
    from srd.c5_monk import monk_disabled_reason
    from srd.c5_scrolls import active_scroll_override, scroll_disabled_reason
    from srd.c5_tier4 import tier4_free_cast_available, tier4_disabled_reason
    from srd.spells_l7_l9 import l7_l9_disabled_reason
    if (
        (ability.paid_slot_level is None or ability.paid_slot_level == ability.slot_level)
        and (
            species_free_cast_available(caster, ability.id)
            or warlock_free_cast_available(caster, ability.id)
            or active_scroll_override(caster, ability.id) is not None
            or tier4_free_cast_available(caster, ability.id, rank=ability.paid_slot_level)
        )
    ):
        needs_slot = False
    for extra_reason in (
        species_disabled_reason(caster, ability, units),
        monk_disabled_reason(caster, ability, units),
        warlock_disabled_reason(caster, ability, units),
        scroll_disabled_reason(caster, ability),
        tier4_disabled_reason(caster, ability, units),
        l7_l9_disabled_reason(caster, ability, units),
    ):
        if extra_reason is not None:
            return False, extra_reason, detail
    paid_slot = ability.paid_slot_level if ability.paid_slot_level is not None else ability.slot_level
    has_any_slot_max = any(getattr(caster, f'spell_slots_{r}_max', 0) for r in (1, 2, 3, 4, 5, 6, 7, 8, 9))
    if needs_slot and ability.paid_slot_level is None:
        from srd.c5_slots import available_ranks
        if not available_ranks(caster, ability.slot_level, ability_id=ability.id):
            if mi_key is not None and not has_any_slot_max:
                return False, "Free Magic Initiate cast used (recharges on Long Rest).", detail
            return False, SLOT_MISSING_REASONS.get(ability.slot_level, NO_SLOTS_REASON), detail
    elif needs_slot and paid_slot >= 2:
        if getattr(caster, f'spell_slots_{paid_slot}', 0) <= 0:
            return False, SLOT_MISSING_REASONS.get(paid_slot, NO_SLOTS_REASON), detail
    elif needs_slot and caster.spell_slots_1 <= 0:
        if mi_key is not None and not has_any_slot_max:
            return False, "Free Magic Initiate cast used (recharges on Long Rest).", detail
        return False, NO_SLOTS_REASON, detail
    if ability.id == "font_convert_slot":
        if caster.spell_slots_1 <= 0:
            return False, FONT_NO_SLOT_REASON, detail
        return True, None, detail
    if ability.id == "font_create_slot":
        if caster.feature_uses.get("sorcery_points", 0) < 2:
            return False, FONT_POINTS_REASON, detail
        return True, None, detail
    if ability.id == "metamagic_empowered" and caster.feature_uses.get(
        "sorcery_points", 0
    ) < 1:
        return False, NO_USES_REASON, detail
    if ability.id == "metamagic_quickened" and caster.feature_uses.get(
        "sorcery_points", 0
    ) < 2:
        return False, FONT_POINTS_REASON, detail
    if ability.id == "hurl_flame" and "produce_flame" not in caster.conditions:
        return False, NO_FLAME_REASON, detail
    if ability.id == "flame_blade_attack" and "flame_blade" not in caster.conditions:
        return False, NO_FLAME_BLADE_REASON, detail
    if ability.id in {
        "searing_smite",
        "ensnaring_strike",
        "divine_smite",
        "shining_smite",
    }:
        hit_id = caster.last_weapon_hit_id
        if not hit_id:
            return False, NO_WEAPON_HIT_REASON, detail
        target = next((item for item in units if item.id == hit_id), None)
        if target is None or target.hp <= 0:
            return False, NO_WEAPON_HIT_REASON, detail
    if ability.id == "lesser_restoration":
        legal = legal_targets(caster, ability, units)
        curable = {"blinded", "deafened", "paralyzed", "poisoned"}
        if not any(curable.intersection(item.conditions) for item in legal):
            return False, NO_CONDITION_REASON, detail
        return True, None, detail
    if ability.id == "mage_armor":
        legal = legal_targets(caster, ability, units)
        unarmored = [item for item in legal if not _wearing_armor(item)]
        if not unarmored:
            return False, MAGE_ARMOR_ARMORED_REASON, detail
        return True, None, detail
    if ability.id == 'animal_friendship' and not legal_targets(caster, ability, units):
        return False, 'No Beasts to charm in this fight.', detail
    if ability.id == 'heat_metal' and not legal_targets(caster, ability, units):
        return False, 'No visible hostile creature within 60 feet is holding or wearing metal.', detail
    if ability.id == 'suggestion' and not legal_targets(caster, ability, units):
        return False, 'No visible hostile creature within 30 feet can hear you.', detail
    if ability.id == 'turn_undead' and not legal_targets(caster, ability, units):
        return False, 'No Undead in range.', detail
    if ability.id == "bardic_inspiration":
        others = [
            item for item in legal_targets(caster, ability, units) if item.id != caster.id
        ]
        if not others:
            return False, BARDIC_SELF_REASON, detail
        if caster.feature_uses.get("bardic", 0) <= 0:
            return False, NO_USES_REASON, detail
        return True, None, detail
    if ability.id in HEAL_IDS:
        if ability.id == 'second_wind' and 'healing_blocked' in caster.conditions and not beneficial_shift:
            return False, 'Chill Touch prevents regaining Hit Points.', detail
        if ability.id == "second_wind":
            if caster.hp >= caster.hp_max and not beneficial_shift:
                return False, SELF_FULL_HP_REASON, detail
            return True, None, detail
        from srd.c5_tier4 import RESTORING_TOUCH_CONDITIONS, has_restoring_touch
        injured = [
            target
            for target in legal_targets(caster, ability, units, botanical_context=botanical_context)
            if (target.hp < target.hp_max and 'healing_blocked' not in target.conditions)
            or (
                ability.id == "lay_on_hands"
                and caster.feature_uses.get("lay_on_hands", 0) >= 5
                and (
                    "poisoned" in target.conditions
                    or (has_restoring_touch(caster) and bool(set(target.conditions) & RESTORING_TOUCH_CONDITIONS))
                )
            )
        ]
        if not injured:
            if ability.id == 'mass_healing_word':
                return False, 'No creature you can see within range can regain Hit Points.', detail
            return False, NO_INJURED_REASON, detail
        return True, None, detail
    from srd.c5_l3_remaining import L3_REMAINING_SPELLS, L3_REMAINING_FOLLOWUPS, l3_remaining_disabled_reason
    if ability.id in L3_REMAINING_SPELLS | L3_REMAINING_FOLLOWUPS or "gaseous_form" in caster.conditions or "melded_in_stone" in caster.conditions:
        rem_reason = l3_remaining_disabled_reason(caster, ability, units)
        if rem_reason is not None:
            return False, rem_reason, detail
    return True, None, detail

# Reviewed Fear consumer registration; requires all associated shared hooks.
ABILITIES["fear"] = AbilityDef(**{'id': 'fear', 'label': 'Fear', 'kind': 'spell', 'cost': 'action', 'slot_level': 3, 'concentration': True, 'duration_rounds': 10, 'range_feet': 30, 'touch': False, 'max_targets': 0, 'target_filter': 'area', 'multi_confirm': False, 'icon': 'fear', 'delivery': 'buff', 'description': '30-ft Cone. Wisdom save or drop held items and become Frightened. Dash away by the safest route each turn. Repeat the save at turn end if the caster is out of line of sight. Concentration, 1 minute.', 'metamagic': '', 'paid_slot_level': None, 'projectile_asset': None, 'save_ability': 'WIS', 'requires_los': True, 'requires_seen': False, 'disabled_reason': None, 'resource': None, 'resource_cost': 1})
from game_c5_revivify import revivify_definition
ABILITIES['revivify'] = revivify_definition()
from srd.c5_classes import install_c5_class_abilities
from srd.c5_l3_spells import install_c5_l3_spells
from srd.c5_l3_remaining import install_c5_l3_remaining_abilities
from srd.c5_l4_l6_spells import install_c5_l4_l6_abilities
from srd.c5_l6_12_classes import install_c5_l6_12_class_abilities
from srd.c5_species import install_c5_species_abilities
from srd.c5_monk import install_c5_monk_abilities
from srd.c5_warlock import install_c5_warlock_abilities
from srd.c5_scrolls import install_c5_scroll_abilities
from srd.c5_tier4 import install_c5_tier4_abilities
from srd.spells_l7_l9 import install_l7_l9_abilities
install_c5_class_abilities(ABILITIES, AbilityDef)
install_c5_l3_spells(ABILITIES, AbilityDef)
install_c5_l3_remaining_abilities(ABILITIES, AbilityDef)
install_c5_l4_l6_abilities(ABILITIES, AbilityDef)
install_c5_l6_12_class_abilities(ABILITIES, AbilityDef)
install_c5_species_abilities(ABILITIES, AbilityDef)
install_c5_monk_abilities(ABILITIES, AbilityDef)
install_c5_warlock_abilities(ABILITIES, AbilityDef)
install_c5_scroll_abilities(ABILITIES, AbilityDef)
install_c5_tier4_abilities(ABILITIES, AbilityDef)
install_l7_l9_abilities(ABILITIES, AbilityDef)
from srd.item_abilities import ITEM_ABILITIES, ITEM_HEAL_IDS
ABILITIES.update(ITEM_ABILITIES)
HEAL_IDS.update(ITEM_HEAL_IDS)
