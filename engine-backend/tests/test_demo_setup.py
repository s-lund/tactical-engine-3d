"""The extracted debug setup must preserve the public session entry points."""
import random
from game import GameSession


def test_wight_art_demo_retains_roster_and_uses_existing_exact_block():
    from srd.monsters_v5 import WIGHT
    game = GameSession(random.Random(17))
    heroes = {uid: (u.position.x, u.position.y) for uid, u in game.units.items() if u.controller == 'player'}
    game.place_wight_demo()
    wight, mage = game.units['wight-1'], game.units['mage-1']
    assert wight.kind == 'wight' and wight.hp_max == WIGHT.hp
    assert max(abs(wight.position.x - mage.position.x), abs(wight.position.y - mage.position.y)) == 1
    assert wight.facing == mage.facing == 'S'
    assert heroes == {uid: (u.position.x, u.position.y) for uid, u in game.units.items() if u.controller == 'player'}
    assert game.units['fighter-1'].kind == 'fighter'


def test_asset_demo_adds_kind_without_replacing_party():
    game = GameSession(random.Random(17))
    heroes = {uid for uid, unit in game.units.items() if unit.controller == "player"}
    game.place_bandit_demo()
    assert game.units["bandit-1"].kind == "bandit_short_sword"
    assert heroes == {uid for uid, unit in game.units.items() if unit.controller == "player"}
    assert game.to_state().width == 15


def test_ability_demo_dispatch_preserves_selection_and_resource_setup():
    game = GameSession(random.Random(17))
    assert game.place_ability_demo("action_surge") is True
    assert game.selected_unit_id == "fighter-1"
    assert game.units["fighter-1"].class_level == 2
    assert not game.units["fighter-1"].action_available
    before = game.to_state().model_dump()
    assert game.place_ability_demo("unknown") is False
    assert game.to_state().model_dump() == before
