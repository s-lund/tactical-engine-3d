"""Held actual GameSession helper probes; shared start/Web/AI calls not installed.

Limited Usage / Recharge X–Y p254; Giant Spider pp350–351;
rules/SRD_CC_v5.2.pdf. These tests invoke the released helper seam directly and
do not claim complete Web action, same-ID contact, movement or live admission.
"""
import random

import pytest

from game import GameSession
from game_botanical_creatures import (
    MONSTER_WEB_USE, botanical_climb_speed_feet, is_spider_climber, is_web_walker,
    monster_web_available, start_botanical_turn,
)
from models import Unit, Vec3
from srd.dice import ScriptedRng
from srd.monsters_v6 import AWAKENED_TREE, GIANT_SPIDER, apply_v6_block


def actual(*, spider=True):
    game = GameSession(random.Random(0))
    game.reset_arena(21, 21)
    unit = Unit(id='enemy', name='Exact monster', controller='ai',
        kind='giant_spider_natural' if spider else 'awakened_tree_natural',
        position=Vec3(x=3, y=3, z=0))
    apply_v6_block(unit, GIANT_SPIDER if spider else AWAKENED_TREE,
        second_language=None if spider else 'elvish')
    game.units[unit.id] = unit
    game.active_unit_id = unit.id
    return game, unit


def test_exact_traits_and_speed_are_printed_not_movement_or_condition_bypass():
    _, spider = actual()
    assert botanical_climb_speed_feet(spider) == 30
    assert is_spider_climber(spider) and is_web_walker(spider)
    spider.conditions.extend(['restrained', 'grappled', 'incapacitated'])
    before = spider.model_copy(deep=True)
    assert botanical_climb_speed_feet(spider) == 30
    assert is_spider_climber(spider) and is_web_walker(spider)
    assert spider == before
    assert monster_web_available(spider) and spider.feature_uses == {}


@pytest.mark.parametrize('kind,block', [
    ('awakened_tree_natural', 'awakened_tree'), ('fighter', ''),
    ('fighter', 'giant_spider'), ('giant_spider_natural', 'awakened_tree'),
])
def test_unrelated_or_mismatched_identity_grants_no_trait_or_recharge(kind, block):
    game, unit = actual()
    unit.kind, unit.stat_block = kind, block
    game.rng = ScriptedRng([])
    before = unit.model_copy(deep=True)
    assert botanical_climb_speed_feet(unit) == 0
    assert not is_spider_climber(unit) and not is_web_walker(unit)
    assert not monster_web_available(unit)
    start_botanical_turn(game, unit)
    assert unit == before


@pytest.mark.parametrize('face', range(1, 7))
@pytest.mark.parametrize('current', [0, 1, None])
def test_actual_start_seam_rolls_once_and_preserves_or_restores_printed_use(face, current):
    game, spider = actual()
    if current is not None:
        spider.feature_uses[MONSTER_WEB_USE] = current
    spider.feature_uses['unrelated'] = 7
    before = spider.model_copy(deep=True)
    game.rng = ScriptedRng([face, 4])
    start_botanical_turn(game, spider)
    expected = 1 if current in (1, None) or face >= 5 else 0
    assert spider.feature_uses == {**before.feature_uses, MONSTER_WEB_USE: expected}
    assert monster_web_available(spider) == bool(expected)
    after = spider.model_copy(deep=True)
    assert spider == before.model_copy(update={'feature_uses': after.feature_uses})
    # The distinct following d6 remains; no repeated recharge or damage/save roll.
    assert game.rng.randint(1, 6) == 4


def test_incapacitated_monster_still_recharges_without_gaining_action_or_freeing_restraints():
    game, spider = actual()
    spider.conditions = ['incapacitated', 'restrained']
    spider.action_available = spider.bonus_available = False
    spider.feature_uses[MONSTER_WEB_USE] = 0
    game.rng = ScriptedRng([5])
    before = spider.model_copy(deep=True)
    start_botanical_turn(game, spider)
    assert spider == before.model_copy(update={'feature_uses': {MONSTER_WEB_USE: 1}})


@pytest.mark.parametrize('damage', ['stale_copy', 'wrong_turn', 'invalid_bool', 'invalid_negative', 'invalid_two'])
def test_refused_start_context_or_use_preserves_real_unit_and_rng(damage):
    game, spider = actual()
    supplied = spider
    if damage == 'stale_copy':supplied = spider.model_copy(deep=True)
    elif damage == 'wrong_turn':game.active_unit_id = 'other'
    elif damage == 'invalid_bool':spider.feature_uses[MONSTER_WEB_USE] = True
    elif damage == 'invalid_negative':spider.feature_uses[MONSTER_WEB_USE] = -1
    elif damage == 'invalid_two':spider.feature_uses[MONSTER_WEB_USE] = 2
    before = spider.model_copy(deep=True)
    game.rng = ScriptedRng([6])
    with pytest.raises(ValueError):start_botanical_turn(game, supplied)
    assert spider == before
    assert game.rng.randint(1, 6) == 6


def test_querying_availability_never_rolls_or_spends_ready_use():
    game, spider = actual()
    spider.feature_uses[MONSTER_WEB_USE] = 1
    game.rng = ScriptedRng([])
    before = spider.model_copy(deep=True)
    for _ in range(3):assert monster_web_available(spider)
    assert spider == before
    # A separate actual Web resolver must own legal-commit spending; this helper
    # neither simulates a hit nor grants a save/target/action callback.


def test_matching_spider_rejects_impostor_game_without_rng_or_unit_mutation():
    from types import SimpleNamespace
    game,spider=actual()
    game.rng=ScriptedRng([6])
    before=spider.model_copy(deep=True)
    fake=SimpleNamespace(units=game.units,active_unit_id=spider.id,rng=game.rng)
    with pytest.raises(ValueError,match='requires_actual_game'):
        start_botanical_turn(fake,spider)
    assert spider==before and game.rng.randint(1,6)==6


def test_unrelated_kind_preserves_noop_without_requiring_game_or_rng():
    _,tree=actual(spider=False)
    before=tree.model_copy(deep=True)
    start_botanical_turn(object(),tree)
    assert tree==before
