"""Botanical reference preparation; arena/AI/Web consumers remain separate.

Monsters → Awakened Plants / Awakened Tree (p257), Giant Spider (pp350–351),
rules/SRD_CC_v5.2.pdf. SRD-derived data: see NOTICE. Historical registries are
unchanged. This registry alone does not register a playable adventure.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from srd.monsters import Attack, Rider, StatBlock, apply_block
from srd.monsters_v5 import block_for as legacy_block_for


class WebAction(BaseModel):
    """Printed monster action, distinct from the concentration spell Web."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    target_count: Literal[1] = 1
    requires_seen: Literal[True] = True
    range_feet: int = Field(default=60, strict=True, ge=0)
    save_ability: Literal['DEX'] = 'DEX'
    save_dc: int = Field(default=13, strict=True, ge=0)
    recharge_faces: tuple[int, ...] = (5, 6)
    armor_class: int = Field(default=10, strict=True, ge=0)
    hit_points: int = Field(default=5, strict=True, ge=1)
    vulnerabilities: tuple[str, ...] = ('fire',)
    immunities: tuple[str, ...] = ('poison', 'psychic')
    condition: Literal['restrained'] = 'restrained'
    until: Literal['web_destroyed'] = 'web_destroyed'


@dataclass(frozen=True)
class BotanicalBlock(StatBlock):
    """Immutable source data follows the existing StatBlock representation."""
    damage_resistances: tuple[str, ...] = ()
    climb_feet: int = 0
    footprint_squares: int = 1
    common_and_another_language: bool = False
    web: WebAction | None = None


AWAKENED_TREE = BotanicalBlock(
    id='awakened_tree', srd_ref='Awakened Tree', page=257,
    size='huge', creature_type='plant', armor_class=13, hp=59,
    hit_dice='7d12 + 14', speed_feet=20, scores=(19, 6, 15, 10, 10, 7),
    saves=dict(STR=4, DEX=-2, CON=2, INT=0, WIS=0, CHA=-2), initiative=-2,
    vulnerabilities=('fire',), damage_resistances=('bludgeoning', 'piercing'),
    passive_perception=10, cr='2', xp=450, footprint_squares=3,
    common_and_another_language=True,
    attacks=(Attack('slam', 'Slam', 'melee', 6, 3, 6, 4, 'bludgeoning', reach_feet=10),),
)

GIANT_SPIDER = BotanicalBlock(
    id='giant_spider', srd_ref='Giant Spider', page=350,
    size='large', creature_type='beast', armor_class=14, hp=26,
    hit_dice='4d10 + 4', speed_feet=30, scores=(14, 16, 12, 2, 11, 4),
    saves=dict(STR=2, DEX=3, CON=1, INT=-4, WIS=0, CHA=-3), initiative=3,
    skills=dict(perception=4, stealth=7), darkvision_feet=60,
    passive_perception=14, cr='1', xp=200, climb_feet=30, footprint_squares=2,
    attacks=(Attack('bite', 'Bite', 'melee', 5, 1, 8, 3, 'piercing',
                    rider=Rider(2, 6, 0, 'poison')),),
    traits=('spider_climb', 'web_walker'), web=WebAction(),
)

V6_BLOCKS = {block.srd_ref: block for block in (AWAKENED_TREE, GIANT_SPIDER)}
V6_BY_ID = {block.id: block for block in V6_BLOCKS.values()}
V6_KINDS = {'Awakened Tree': 'awakened_tree_natural',
            'Giant Spider': 'giant_spider_natural'}


def resolve(srd_ref: str) -> BotanicalBlock:
    """Only the exact pinned names resolve; do not silently choose another block."""
    try:
        return V6_BLOCKS[srd_ref]
    except KeyError as exc:
        raise ValueError(f'Unknown botanical SRD reference: {srd_ref}') from exc


def block_for(unit) -> StatBlock | None:
    return V6_BY_ID.get(getattr(unit, 'stat_block', '')) or legacy_block_for(unit)


def apply_v6_block(unit, block: BotanicalBlock, *, second_language: str | None = None):
    """Overlay a fresh arena Unit; kind/art binding belongs to the arena owner.

    Creature Size and Space (p16), rules/SRD_CC_v5.2.pdf: Large10 feet/Huge15
    feet map to2×2/3×3. Elvish is the botanical authoring choice, not a universal
    Awakened Tree language. This does not implement climbing/Web/AI consumers.
    """
    if V6_BY_ID.get(block.id) != block:
        raise ValueError('Only the exact botanical blocks can use this overlay.')
    if block.common_and_another_language and (not second_language or second_language == 'common'):
        raise ValueError('Awakened Tree requires Common and a distinct language.')
    apply_block(unit, block)
    # Preserve the printed skill bonuses in the existing proficiency fields;
    # this representation does not invent an extra class feature for monsters.
    from srd.checks import SKILL_ABILITY
    from srd.dice import ability_modifier
    unit.expertise_skills = [skill for skill, bonus in block.skills.items()
        if bonus == ability_modifier(getattr(unit, SKILL_ABILITY[skill])) + 2 * block.proficiency_bonus]
    unit.damage_resistances = list(block.damage_resistances)
    unit.footprint_w = unit.footprint_h = block.footprint_squares
    unit.languages = ['common', second_language] if block.common_and_another_language else []
    unit.granted_abilities = []
    # The shared foundation adds these fields. Never retain a caster's tier-three
    # capacity when a newly constructed creature is overlaid after integration.
    if hasattr(unit, 'spell_slots_3'):
        unit.spell_slots_3 = unit.spell_slots_3_max = 0
    return unit
