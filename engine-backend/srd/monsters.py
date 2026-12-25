"""Exact SRD 5.2 stat blocks for candidate-v2 district encounters (BM12).

Monsters → Skeleton (p.322), Zombie (p.340), Ghoul (p.285), Cultist and Cultist
Fanatic (p.275), rules/SRD_CC_v5.2.pdf; see NOTICE. The frozen sandbox sheets in
srd/sheets.py are unchanged: these blocks apply only to units whose
`stat_block` is set by a v2 district arena, so legacy fights keep their outcomes.
Every numeric value below is copied from the stat block; derived values (ability
modifiers, save proficiency) are checked against it in tests.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rider:
    """Extra damage on a hit: dice (doubled on a critical hit) plus a flat amount."""
    dice: int
    die: int
    flat: int
    damage_type: str


@dataclass(frozen=True)
class SaveEffect:
    """A condition imposed on a hit unless the target succeeds on a save."""
    ability: str  # 'CON'
    dc: int
    condition: str
    until: str  # 'end_of_target_next_turn'
    exempt_creature_types: tuple[str, ...] = ()
    exempt_species: tuple[str, ...] = ()


@dataclass(frozen=True)
class Attack:
    id: str
    name: str
    kind: str  # 'melee' or 'ranged_weapon'
    bonus: int
    dice: int
    die: int
    modifier: int
    damage_type: str
    reach_feet: int = 5
    range_feet: int = 0  # normal range for ranged weapons
    long_range_feet: int = 0
    rider: Rider | None = None
    on_hit: SaveEffect | None = None


@dataclass(frozen=True)
class Spellcasting:
    ability: str
    save_dc: int
    attack_bonus: int
    at_will: tuple[str, ...]
    per_day: dict[str, int]
    bonus_per_day: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class StatBlock:
    id: str
    srd_ref: str
    page: int
    size: str
    creature_type: str
    armor_class: int
    hp: int
    hit_dice: str
    speed_feet: int
    scores: tuple[int, int, int, int, int, int]  # Str Dex Con Int Wis Cha
    saves: dict[str, int]  # printed SAVE column, all six abilities
    initiative: int
    skills: dict[str, int] = field(default_factory=dict)
    vulnerabilities: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    darkvision_feet: int = 0
    passive_perception: int = 10
    gear: tuple[str, ...] = ()
    cr: str = '0'
    xp: int = 0
    proficiency_bonus: int = 2
    attacks: tuple[Attack, ...] = ()
    multiattack: tuple[str, ...] = ()
    traits: tuple[str, ...] = ()
    spellcasting: Spellcasting | None = None


SKELETON = StatBlock(
    id='skeleton', srd_ref='Skeleton', page=322, size='medium', creature_type='undead',
    armor_class=14, hp=13, hit_dice='2d8 + 4', speed_feet=30,
    scores=(10, 16, 15, 6, 8, 5),
    saves=dict(STR=0, DEX=3, CON=2, INT=-2, WIS=-1, CHA=-3), initiative=3,
    vulnerabilities=('bludgeoning',), damage_immunities=('poison',),
    condition_immunities=('exhaustion', 'poisoned'), darkvision_feet=60, passive_perception=9,
    gear=('shortbow', 'shortsword'), cr='1/4', xp=50,
    attacks=(
        Attack('shortsword', 'Shortsword', 'melee', 5, 1, 6, 3, 'piercing'),
        Attack('shortbow', 'Shortbow', 'ranged_weapon', 5, 1, 6, 3, 'piercing', reach_feet=0,
               range_feet=80, long_range_feet=320),
    ),
)

ZOMBIE = StatBlock(
    id='zombie', srd_ref='Zombie', page=340, size='medium', creature_type='undead',
    armor_class=8, hp=15, hit_dice='2d8 + 6', speed_feet=20,
    scores=(13, 6, 16, 3, 6, 5),
    saves=dict(STR=1, DEX=-2, CON=3, INT=-4, WIS=0, CHA=-3), initiative=-2,
    damage_immunities=('poison',), condition_immunities=('exhaustion', 'poisoned'),
    darkvision_feet=60, passive_perception=8, cr='1/4', xp=50,
    attacks=(Attack('slam', 'Slam', 'melee', 3, 1, 8, 1, 'bludgeoning'),),
    traits=('undead_fortitude',),
)

GHOUL = StatBlock(
    id='ghoul', srd_ref='Ghoul', page=285, size='medium', creature_type='undead',
    armor_class=12, hp=22, hit_dice='5d8', speed_feet=30,
    scores=(13, 15, 10, 7, 10, 6),
    saves=dict(STR=1, DEX=2, CON=0, INT=-2, WIS=0, CHA=-2), initiative=2,
    damage_immunities=('poison',), condition_immunities=('charmed', 'exhaustion', 'poisoned'),
    darkvision_feet=60, passive_perception=10, cr='1', xp=200,
    attacks=(
        Attack('bite', 'Bite', 'melee', 4, 1, 6, 2, 'piercing', rider=Rider(1, 6, 0, 'necrotic')),
        Attack('claw', 'Claw', 'melee', 4, 1, 4, 2, 'slashing',
               on_hit=SaveEffect('CON', 10, 'paralyzed', 'end_of_target_next_turn',
                                 exempt_creature_types=('undead',), exempt_species=('elf',))),
    ),
    multiattack=('bite', 'bite'),
)

CULTIST = StatBlock(
    id='cultist', srd_ref='Cultist', page=275, size='medium', creature_type='humanoid',
    armor_class=12, hp=9, hit_dice='2d8', speed_feet=30,
    scores=(11, 12, 10, 10, 11, 10),
    saves=dict(STR=0, DEX=1, CON=0, INT=0, WIS=2, CHA=0), initiative=1,
    skills=dict(deception=2, religion=2), passive_perception=10,
    gear=('leather', 'sickle'), cr='1/8', xp=25,
    attacks=(Attack('ritual_sickle', 'Ritual Sickle', 'melee', 3, 1, 4, 1, 'slashing',
                    rider=Rider(0, 0, 1, 'necrotic')),),
)

CULTIST_FANATIC = StatBlock(
    id='cultist_fanatic', srd_ref='Cultist Fanatic', page=275, size='medium', creature_type='humanoid',
    armor_class=13, hp=44, hit_dice='8d8 + 8', speed_feet=30,
    scores=(11, 14, 12, 10, 14, 13),
    saves=dict(STR=0, DEX=2, CON=1, INT=0, WIS=4, CHA=1), initiative=2,
    skills=dict(deception=3, persuasion=3, religion=2), passive_perception=12,
    gear=('holy_symbol', 'leather'), cr='2', xp=450,
    attacks=(Attack('pact_blade', 'Pact Blade', 'melee', 4, 1, 8, 2, 'slashing',
                    rider=Rider(2, 6, 0, 'necrotic')),),
    spellcasting=Spellcasting(ability='wisdom', save_dc=12, attack_bonus=4,
                              at_will=('light', 'thaumaturgy'),
                              per_day={'command': 2, 'hold_person': 1},
                              bonus_per_day={'spiritual_weapon': 2}),
)

BLOCKS: dict[str, StatBlock] = {b.srd_ref: b for b in (SKELETON, ZOMBIE, GHOUL, CULTIST, CULTIST_FANATIC)}
BY_ID: dict[str, StatBlock] = {b.id: b for b in BLOCKS.values()}


def block_for(unit) -> StatBlock | None:
    return BY_ID.get(getattr(unit, 'stat_block', '') or '')


def attack_profile(attack: Attack) -> dict:
    """Unit attack fields for one stat-block attack (for GameSession profiles)."""
    ranged = attack.kind == 'ranged_weapon'
    return dict(attack_name=attack.name, attack_kind=attack.kind, attack_bonus=attack.bonus,
                damage_dice=attack.dice, damage_die=attack.die, damage_modifier=attack.modifier,
                damage_type=attack.damage_type,
                range_feet=attack.range_feet if ranged else attack.reach_feet,
                projectile_asset='mage_bolt' if ranged else None,
                projectile_style='missile' if ranged else None, weapon_properties=[],
                melee_attack=attack.bonus, melee_damage=attack.modifier)


def apply_block(unit, block: StatBlock):
    """Overlay an exact stat block on a freshly built arena unit (kind keeps art).

    The sandbox sheet applied first is replaced field by field; nothing else of
    the frozen sheet survives into the rules this block defines.
    """
    from srd.sheets import squares_from_speed
    unit.stat_block = block.id
    (unit.strength, unit.dexterity, unit.constitution, unit.intelligence, unit.wisdom,
     unit.charisma) = block.scores
    unit.proficiency_bonus = block.proficiency_bonus
    unit.armor_class = unit.melee_defense = block.armor_class
    unit.hp_max = unit.hp = block.hp
    unit.speed_feet = block.speed_feet
    unit.movement_max = unit.movement_remaining = squares_from_speed(block.speed_feet)
    unit.size = block.size
    unit.creature_type = block.creature_type
    unit.damage_vulnerabilities = list(block.vulnerabilities)
    unit.damage_immunities = list(block.damage_immunities)
    unit.damage_resistances = []
    unit.condition_immunities = list(block.condition_immunities)
    unit.darkvision_feet = block.darkvision_feet
    unit.skills = list(block.skills)
    unit.expertise_skills = []
    unit.sleeps = block.creature_type != 'undead'
    unit.action_available = unit.bonus_available = unit.reaction_available = True
    for key, value in attack_profile(block.attacks[0]).items():
        setattr(unit, key, value)
    unit.feature_uses = {}
    unit.spellcasting_ability = ''
    unit.spell_slots_1 = unit.spell_slots_1_max = unit.spell_slots_2 = unit.spell_slots_2_max = 0
    if block.spellcasting:
        unit.spellcasting_ability = block.spellcasting.ability
        for spell, uses in {**block.spellcasting.per_day, **block.spellcasting.bonus_per_day}.items():
            unit.feature_uses[f'block:{spell}'] = uses
    return unit
