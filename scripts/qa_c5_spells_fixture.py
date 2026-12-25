"""Disposable diagnostic C5 spell controls; never earned progression."""
from pathlib import Path
import sys


def make_aid():
    """Owned Life5 diagnostic; real dispatcher, never earned progression."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm28_aid_consumers import arena
    from grid import Grid
    from models import SelectAction
    game, caster, _allies = arena()
    # The mechanics helper deliberately clears its arena. A visual fixture
    # needs actual tiles and the existing Cleric art, then normal selection.
    game.grid = Grid(width=15, height=15)
    caster.kind = 'cleric'
    game.apply(SelectAction(unit_id=caster.id))
    return game


def make_revivify():
    """Actual native-death and consent diagnostic; never earned/material proof."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm28_revivify_production_hooks import _combat
    from models import SelectAction
    host = _combat()
    game = host._work.game
    game.selected_unit_id = None
    game.apply(SelectAction(unit_id='cleric'))
    return game


def make_mass_word():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm28_mass_word_consumer import setup
    from game import _hero
    from models import SelectAction
    from srd.dying import mark_zero_hp
    game, caster, enemy = setup()
    game.units.pop(caster.id)
    caster.id, caster.name, caster.kind = 'cleric', 'Dawn', 'cleric'
    game.units[caster.id] = caster
    fighter = _hero('fighter', 'Ada', 'fighter', (6, 6), 'N')
    fighter.hp, fighter.hp_max = 10, 40
    rogue = _hero('rogue', 'Shade', 'elf_rogue', (8, 6), 'N')
    rogue.hp, rogue.hp_max = 0, 35
    mark_zero_hp(rogue)
    rogue.action_available = rogue.bonus_available = rogue.reaction_available = False
    game.units.update({fighter.id: fighter, rogue.id: rogue})
    game.deployment_pending = False
    game.selected_unit_id = None
    game.apply(SelectAction(unit_id=caster.id))
    return game


def make_fear():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm28_fear_consumers import arena
    game, _, _ = arena()
    return game


def make_rogue(*, uncanny=False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from game import GameSession
    from test_bm27_rogue_consumers import encounter
    game, rogue, enemy, _ = encounter((GameSession, None),
        [15, 3, 4, 4, 1] + [6] * 60, rogue_defender=uncanny, kit=True)
    rogue.name = 'Shade'
    if uncanny:
        game._queue_combat_intent(enemy.id, rogue.id)
    return game
