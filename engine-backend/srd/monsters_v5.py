"""Exact SRD 5.2 Specter and Wight stat blocks for candidate-v5 districts (BM20).

Monsters → Specter (p.324) and Wight (p.338), rules/SRD_CC_v5.2.pdf; see NOTICE.
The frozen BM12 registry (srd/monsters.py) and the sandbox sheets in
srd/sheets.py stay byte-identical: these blocks apply only to units whose
`stat_block` a v5 district arena sets, so the sandbox and Hollowbeck specter
keep their simplified sheet. Every numeric value is copied from the stat block.

Declared adaptations (docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md):
- Arenas are flat: the Specter's Fly 50 ft. (hover) is its movement on the
  ground grid. It is immune to Prone, so it never falls.
- Arenas have no objects: Incorporeal Movement's Force damage for ending a turn
  inside an object never applies; moving through creatures as Difficult Terrain does.
- Arenas are underground: Sunlight Sensitivity never applies.
- The Wight's Life Drain does not raise slain Humanoids as zombies (no corpse
  model or 24-hour consequence).
"""
from __future__ import annotations

from dataclasses import dataclass

from srd.monsters import BY_ID as V2_BY_ID, Attack, Rider, StatBlock, apply_block


@dataclass(frozen=True)
class SaveDrain:
    """A save-based Life Drain: failure deals the damage and lowers the target's
    Hit Point maximum by the damage taken; success has no effect."""
    id: str
    name: str
    ability: str  # 'CON'
    dc: int
    reach_feet: int
    dice: int
    die: int
    modifier: int
    damage_type: str


@dataclass(frozen=True)
class DrainBlock(StatBlock):
    damage_resistances: tuple[str, ...] = ()
    fly_feet: int = 0
    hover: bool = False
    # Attacks whose damage lowers the target's Hit Point maximum by the damage taken.
    drain_attacks: tuple[str, ...] = ()
    save_drain: SaveDrain | None = None


SPECTER = DrainBlock(
    id='specter', srd_ref='Specter', page=324, size='medium', creature_type='undead',
    armor_class=12, hp=22, hit_dice='5d8', speed_feet=30,
    scores=(1, 14, 11, 10, 10, 11),
    saves=dict(STR=-5, DEX=2, CON=0, INT=0, WIS=0, CHA=0), initiative=2,
    damage_resistances=('acid', 'bludgeoning', 'cold', 'fire', 'lightning', 'piercing', 'slashing',
                        'thunder'),
    damage_immunities=('necrotic', 'poison'),
    condition_immunities=('charmed', 'exhaustion', 'grappled', 'paralyzed', 'petrified', 'poisoned',
                          'prone', 'restrained', 'unconscious'),
    darkvision_feet=60, passive_perception=10, cr='1', xp=200,
    fly_feet=50, hover=True,
    attacks=(Attack('life_drain', 'Life Drain', 'melee', 4, 2, 6, 0, 'necrotic'),),
    drain_attacks=('life_drain',),
    traits=('incorporeal_movement', 'sunlight_sensitivity'),
)

WIGHT = DrainBlock(
    id='wight', srd_ref='Wight', page=338, size='medium', creature_type='undead',
    armor_class=14, hp=82, hit_dice='11d8 + 33', speed_feet=30,
    scores=(15, 14, 16, 10, 13, 15),
    saves=dict(STR=2, DEX=2, CON=3, INT=0, WIS=1, CHA=2), initiative=4,
    skills=dict(perception=3, stealth=4),
    damage_resistances=('necrotic',),
    damage_immunities=('poison',), condition_immunities=('exhaustion', 'poisoned'),
    darkvision_feet=60, passive_perception=13, gear=('studded_leather',), cr='3', xp=700,
    attacks=(
        Attack('necrotic_sword', 'Necrotic Sword', 'melee', 4, 1, 8, 2, 'slashing',
               rider=Rider(1, 8, 0, 'necrotic')),
        Attack('necrotic_bow', 'Necrotic Bow', 'ranged_weapon', 4, 1, 8, 2, 'piercing', reach_feet=0,
               range_feet=150, long_range_feet=600, rider=Rider(1, 8, 0, 'necrotic')),
    ),
    # Two attacks with Necrotic Sword or Necrotic Bow in any combination; one may
    # be replaced by Life Drain. The combination is chosen per turn (game_monsters).
    multiattack=('necrotic_sword', 'necrotic_sword'),
    save_drain=SaveDrain('life_drain', 'Life Drain', 'CON', 13, 5, 1, 8, 2, 'necrotic'),
    traits=('sunlight_sensitivity',),
)

V5_BLOCKS: dict[str, DrainBlock] = {b.srd_ref: b for b in (SPECTER, WIGHT)}
V5_BY_ID: dict[str, DrainBlock] = {b.id: b for b in V5_BLOCKS.values()}
# Exact PDF names → UnitKind. The frozen adventure/srd_ref.py stays unchanged;
# "wight" uses the idle-fallback billboard until BM19a art.
V5_KINDS = {'Specter': 'specter', 'Wight': 'wight'}


def block_for(unit) -> StatBlock | None:
    """The exact block of a district creature from either registry."""
    key = getattr(unit, 'stat_block', '') or ''
    return V5_BY_ID.get(key) or V2_BY_ID.get(key)


def incorporeal(unit) -> bool:
    block = V5_BY_ID.get(getattr(unit, 'stat_block', '') or '')
    return block is not None and 'incorporeal_movement' in block.traits


def apply_v5_block(unit, block: DrainBlock):
    """apply_block plus the fields the BM12 overlay has no slot for."""
    from srd.sheets import squares_from_speed
    apply_block(unit, block)
    unit.damage_resistances = list(block.damage_resistances)
    if block.fly_feet:
        # Declared adaptation: flight is ground movement on a flat arena.
        unit.speed_feet = block.fly_feet
        unit.movement_max = unit.movement_remaining = squares_from_speed(block.fly_feet)
    return unit
