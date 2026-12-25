"""A completed story reward cannot be collected again, including after reload."""
import pytest

from adventure.loader import load_hollowbeck
from adventure.world import WorldSession


def test_settlement_is_once_only_and_stays_paid_after_reload():
    world = WorldSession(ir=load_hollowbeck())
    world.do('talk:actor.bettan')
    world.do('dialogue:opt.accept')
    world.do('dialogue:opt.leave_terms')
    # Setup the authored negotiated ending; no combat acceptance is claimed here.
    world.flags.add('flag.vale_bargain')
    world.prisoners = {key: 'returned' for key in world.prisoners}
    world.do('settle')
    money, xp = world.currency, world.party_xp
    assert 'settle' not in {action.id for action in world.to_state().world.actions}
    with pytest.raises(ValueError):
        world.do('settle')
    assert (world.currency, world.party_xp) == (money, xp)
    snapshot = world.snapshot()
    restored = WorldSession(ir=load_hollowbeck())
    restored._restore(snapshot)
    assert 'settle' not in {action.id for action in restored.to_state().world.actions}
    with pytest.raises(ValueError):
        restored._settle_quest()
    assert (restored.currency, restored.party_xp) == (money, xp)


def test_returning_prisoners_after_vale_combat_keeps_settlement_available():
    world = WorldSession(ir=load_hollowbeck())
    world.do('talk:actor.bettan')
    world.do('dialogue:opt.accept')
    world.do('dialogue:opt.leave_terms')
    # Bounded aftermath setup; the normal UI combat route is recorded separately.
    world.flags.update({'flag.vale_dead', 'flag.mine_known', 'flag.dig_floor_cleared'})
    world.prisoners = {key: 'freed' for key in world.prisoners}
    world.escort = set(world.prisoners)
    before = world.currency
    world.do('return-prisoners')
    assert not world.quest_rewarded
    assert world.currency == before
    assert 'settle' in {action.id for action in world.to_state().world.actions}
    restored = WorldSession(ir=load_hollowbeck())
    restored._restore(world.snapshot())
    restored.do('settle')
    assert restored.currency == before + 150
    assert restored.quest_rewarded
    assert 'settle' not in {action.id for action in restored.to_state().world.actions}
    with pytest.raises(ValueError):
        restored.do('settle')
    assert restored.currency == before + 150
