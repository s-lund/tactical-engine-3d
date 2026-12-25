"""Actual elapsed Aid hook scope; Aid107, SRD_CC_v5.2.pdf; see NOTICE."""
from copy import deepcopy
import random

import pytest

from test_bm28_aid_consumers import arena, seed_source


def test_real_quiet_world_clock_never_spends_rules_rng_on_discarded_scenery():
    from adventure.world import WorldSession
    from models import CharacterDraft
    from srd.character import finalize_character
    record = finalize_character(CharacterDraft(name="Walker", species_id="human",
        background_id="soldier", class_id="fighter"))
    world = WorldSession(party=[record], rng=random.Random(514))
    before = world.rng.getstate()
    hp = deepcopy(world.party_hp)
    world._elapse(10)
    assert world.elapsed_rounds == 10 and world.party_hp == hp
    assert world.rng.getstate() == before


def owners(game):
    return (deepcopy([unit.model_dump(mode="json") for unit in game.units.values()]),
            game.campaign_round_origin, game.round_number, game.rng.getstate())


@pytest.mark.parametrize("empty_carrier", [False, True])
def test_ordinary_elapsed_clock_does_not_project_unrelated_recipient_hp(empty_carrier):
    game, _, allies = arena()
    unrelated = allies[-1]
    unrelated.hp = unrelated.hp_max + 17
    if empty_carrier:
        unrelated.spell_modifiers["aid_sources"] = {"next_serial": 3, "sources": []}
    units_before, origin, round_number, rng = owners(game)
    game._aid_finish_elapsed_round(51)
    assert [unit.model_dump(mode="json") for unit in game.units.values()] == units_before
    assert game.campaign_round_origin == origin + 1
    assert game.round_number == round_number and game.rng.getstate() == rng


@pytest.mark.parametrize("corruption", ["serial", "extra", "rows", "bonus", "timer", "boolean"])
def test_empty_carrier_or_mirror_corruption_refuses_before_actual_clock(corruption):
    game, _, allies = arena()
    seed_source(game, allies[0], rank=2, rounds=1)
    later = allies[-1]
    later.spell_modifiers["aid_sources"] = {"next_serial": 2, "sources": []}
    if corruption == "serial":
        later.spell_modifiers["aid_sources"]["next_serial"] = 0
    elif corruption == "extra":
        later.spell_modifiers["aid_sources"]["invented"] = 1
    elif corruption == "rows":
        later.spell_modifiers["aid_sources"]["sources"] = ()
    elif corruption == "bonus":
        later.feature_uses["aid_bonus"] = 5
        later.timed_conditions["aid"] = 1
    elif corruption == "timer":
        later.timed_conditions["aid"] = 1
    else:
        later.feature_uses["aid_bonus"] = False
    before = owners(game)
    with pytest.raises(ValueError):
        game._aid_finish_elapsed_round(51)
    assert owners(game) == before


@pytest.mark.parametrize("hook", ["endpoint", "span"])
def test_later_active_hp_projection_failure_preserves_earlier_expiry_clock_and_rng(hook):
    game, _, allies = arena()
    seed_source(game, allies[0], rank=2, rounds=1)
    seed_source(game, allies[-1], rank=2, rounds=1)
    allies[-1].hp = allies[-1].hp_max + 1
    before = owners(game)
    with pytest.raises(ValueError, match="Current HP cannot exceed"):
        if hook == "endpoint":
            game._aid_finish_elapsed_round(51)
        else:
            game._aid_elapsed(1, now_round=51)
    assert owners(game) == before
