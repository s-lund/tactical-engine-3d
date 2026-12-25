"""Disposable keyboard-parity arena (TKT-123): one fight that touches every
keyboard-selectable list the backend publishes.

Setup only. Deployment, Initiative, movement, attacks, the post-hit decision and
the area cast all resolve through the ordinary dispatcher afterwards. Rules in
play: Combat (The Order of Combat, Movement and Position, Making an Attack),
Rogue -> Cunning Strike and Spell Descriptions -> Fireball, all from
rules/SRD_CC_v5.2.pdf; attribution in NOTICE. Not an earned party.
"""
import random

from combat import apply_kind_stats
from game import GameSession, _hero
from models import Unit, Vec3
from srd.creatures_borders import TROLL, apply_borders_block

# Rolled in unit-id order: cleaver, fighter-1 (a Champion rolls twice), mage-1,
# rogue-1, troll. Fighter, rogue and wizard therefore act before either enemy.
INITIATIVE = (2, 20, 20, 10, 14, 1)


class ParityRng(random.Random):
    """Fixed dice, so eight runs differ only by input device and camera yaw."""

    def __init__(self):
        super().__init__(123)
        self.initiative = list(INITIATIVE)

    def randint(self, a, b):
        if (a, b) == (1, 20):
            return self.initiative.pop(0) if self.initiative else 15
        return (a + b) // 2


def make_keyboard_parity():
    game = GameSession(rng=ParityRng())
    game.reset_arena(15, 15)
    fighter = _hero('fighter-1', 'Bram', 'fighter', (7, 12), 'N', class_kit='fighter')
    rogue = _hero('rogue-1', 'Shade', 'elf_rogue', (6, 12), 'N', class_kit='rogue')
    mage = _hero('mage-1', 'Tamsin', 'mage', (8, 12), 'N', class_kit='wizard')
    for hero, subclass in ((fighter, 'champion'), (rogue, 'thief'), (mage, 'evoker')):
        hero.class_level, hero.subclass, hero.origin_feat = 5, subclass, ''
        hero.proficiency_bonus = 3
        hero.hp = hero.hp_max = 60
    mage.granted_abilities = [*mage.granted_abilities, 'fireball']
    mage.spell_slots_3 = mage.spell_slots_3_max = 2
    # One hit removes the goblin, so its focus stop disappears mid-journey.
    goblin = apply_kind_stats(Unit(id='cleaver', name='Goblin', kind='goblin_spear', controller='ai',
                                   position=Vec3(x=5, y=10, z=0), facing='S'))
    goblin.hp = goblin.hp_max = 1
    # A 2x2 creature whose anchor (6, 8) is out of the fighter's reach from (6, 10).
    troll = apply_borders_block(Unit(id='troll', name='Troll', kind='troll', controller='ai',
                                     position=Vec3(x=6, y=8, z=0), facing='S'), TROLL)
    game.units = {u.id: u for u in (fighter, rogue, mage, goblin, troll)}
    game.begin_deployment(encounter='attacking', approach='S')
    return game
