"""Actual Aid107/Combining106/Healing17/Disciple39; SRD_CC_v5.2.pdf; NOTICE.

Synthetic source-valid L5 characters exercise real GameSession and existing
resource/healing/dying primitives. These are not earned-player or visual gates.
The composed ignored packet separately exercises actual shared clock/API/load.
"""

from copy import deepcopy
import random

import pytest

from game import GameSession
from game_c5_aid import C5AidMixin, validate_aid_units
from models import CastAction, CharacterDraft, EndTurnAction, SettleCombatAction, Unit, Vec3
from srd.abilities import get_ability
from srd.c5_aid import plan_aid_cast, read_aid
from srd.character import finalize_character, unit_from_character
from srd.drain import reduce_hp_max
from srd.dying import mark_zero_hp


if issubclass(GameSession, C5AidMixin):
    AidGame = GameSession
else:
    class AidGame(C5AidMixin, GameSession):
        pass


def arena():
    record = finalize_character(CharacterDraft(name="Dawn", species_id="human",
        background_id="acolyte", class_id="cleric"))
    record.class_level, record.xp, record.subclass = 5, 6500, "life_domain"
    caster = unit_from_character(record, (4, 4), "N", unit_id=record.id)
    assert "aid" in caster.granted_abilities
    game = AidGame(rng=random.Random(714))
    game.clear_arena()
    game.units = {caster.id: caster}
    game.selected_unit_id = caster.id
    game.active_side = "player"
    game.campaign_round_origin = 50
    game.initiative_order = [caster.id]
    game.initiative_counts = {caster.id: 20}
    game.initiative_rolls = {caster.id: [17]}
    game.initiative_index, game.round_number = 0, 1
    game.active_unit_id = caster.id
    recipients = []
    for index in range(3):
        unit = Unit(id=f"ally{index}", name=f"Ally {index}", kind="fighter",
            controller="player", position=Vec3(x=4 + index, y=3), hp=12, hp_max=30)
        game.units[unit.id] = unit
        recipients.append(unit)
    return game, caster, recipients


def confirm(game, caster, targets, rank=3):
    return game.apply(CastAction(unit_id=caster.id, ability_id="aid", slot_level=rank,
        confirm=True, target_ids=[u.id for u in targets]))


def settle(game):
    while game._pending is not None:
        game.apply(SettleCombatAction())


def seed_source(game, target, *, rank, rounds, caster="another"):
    plan = plan_aid_cast(target, caster_id=caster, effective_rank=rank, duration_rounds=rounds)
    game._aid_apply_plan(target, plan, now_round=50)


def snapshot(game):
    return deepcopy([u.model_dump(mode="json") for u in game.units.values()]), game.rng.getstate()


def test_real_confirm_uses_actual_third_slot_once_three_distinct_creatures_and_no_rng():
    game, caster, allies = arena()
    before = caster.spell_slots_2, caster.spell_slots_3, game.rng.getstate()
    state = confirm(game, caster, allies)
    assert [(u.hp, u.hp_max) for u in allies] == [(22, 40)] * 3
    assert caster.spell_slots_2 == before[0] and caster.spell_slots_3 == before[1] - 1
    assert not caster.action_available and caster.bonus_available
    assert caster.leveled_spell_this_turn and game.rng.getstate() == before[2]
    assert state.playback is not None
    assert all(read_aid(u).winner.caster_id == caster.id for u in allies)
    settle(game)
    assert [(u.hp, u.hp_max) for u in allies] == [(22, 40)] * 3
    assert caster.spell_slots_3 == before[1] - 1


@pytest.mark.parametrize("rank,bonus", [(2, 5), (3, 10)])
def test_paid_effective_rank_full_hp_self_and_duration(rank, bonus):
    game, caster, _ = arena()
    before = caster.hp_max
    caster.hp = before
    confirm(game, caster, [caster], rank)
    assert (caster.hp, caster.hp_max) == (before + bonus, before + bonus)
    source = read_aid(caster).winner
    assert source.effective_rank == rank and source.remaining_rounds == 4800


@pytest.mark.parametrize("bad", ["duplicate", "four", "enemy", "scenery", "dead", "zero_max", "distant", "blocked"])
def test_actual_invalid_cast_preserves_all_recipients_slots_economy_and_rng(bad):
    game, caster, allies = arena()
    targets = [allies[0]]
    if bad == "duplicate":
        targets *= 2
    elif bad == "four":
        targets = [caster, *allies]
    elif bad == "enemy":
        allies[0].controller = "ai"
    elif bad == "scenery":
        allies[0].controller = "scenery"
    elif bad == "dead":
        allies[0].dead = True
    elif bad == "zero_max":
        allies[0].hp = allies[0].hp_max = 0
    elif bad == "distant":
        allies[0].position = Vec3(x=13, y=13)
    else:
        allies[0].position = Vec3(x=4, y=0)
        wall = Unit(id="wall", name="Wall", kind="huge_boulder", controller="scenery",
            position=Vec3(x=4, y=2), blocks_los=True, cover_degree="total")
        game.units[wall.id] = wall
    before = snapshot(game)
    with pytest.raises(ValueError):
        confirm(game, caster, targets)
    assert snapshot(game) == before


def test_covered_equal_cast_is_whole_noop_before_spend_and_no_fresh_hp():
    game, caster, allies = arena()
    seed_source(game, allies[0], rank=3, rounds=4800)
    before = snapshot(game)
    with pytest.raises(ValueError, match="No selected"):
        confirm(game, caster, [allies[0]])
    assert snapshot(game) == before


def test_same_rank_extension_retains_both_sources_without_fresh_hp():
    game, caster, allies = arena()
    seed_source(game, allies[0], rank=3, rounds=3)
    before = allies[0].hp, allies[0].hp_max
    confirm(game, caster, [allies[0]])
    assert (allies[0].hp, allies[0].hp_max) == before
    assert len(read_aid(allies[0]).sources) == 2
    assert read_aid(allies[0]).winner.caster_id == caster.id
    game._aid_elapsed(3, now_round=53)
    assert len(read_aid(allies[0]).sources) == 1
    assert (allies[0].hp, allies[0].hp_max) == before


def test_weaker_longer_cast_resumes_after_stronger_expiry_without_fresh_healing():
    game, caster, allies = arena()
    target = allies[0]
    seed_source(game, target, rank=3, rounds=2)
    confirm(game, caster, [target], rank=2)
    target.hp = 8
    game._aid_elapsed(2, now_round=52)
    assert (target.hp, target.hp_max) == (3, 35)
    assert read_aid(target).winner.caster_id == caster.id
    game._aid_elapsed(4798, now_round=4850)
    assert (target.hp, target.hp_max) == (0, 30)
    assert "downed" in target.conditions and not target.dead
    assert not target.action_available and target.dropped_weapon


def test_two_actual_paid_casters_retain_independent_sources_after_caster_death():
    game, first, allies = arena()
    record = finalize_character(CharacterDraft(name="Second", species_id="human",
        background_id="acolyte", class_id="cleric"))
    record.class_level, record.xp, record.subclass = 5, 6500, "life_domain"
    second = unit_from_character(record, (3, 3), "S", unit_id=record.id)
    game.units[second.id] = second
    confirm(game, first, [allies[0]], rank=3)
    settle(game)
    game._aid_elapsed(1, now_round=51)
    game.initiative_order.append(second.id)
    game.initiative_counts[second.id], game.initiative_rolls[second.id] = 15, [12]
    game._start_individual_turn(second)
    game.selected_unit_id = second.id
    confirm(game, second, [allies[0]], rank=2)
    assert {row.caster_id for row in read_aid(allies[0]).sources} == {first.id, second.id}
    assert first.spell_slots_3 == 1 and second.spell_slots_2 == 2
    reduce_hp_max(first, first.hp_max)  # Actual maximum-zero death, no invented revival.
    game._remove_dead(first.id)
    assert first.dead
    game._aid_elapsed(4799, now_round=4850)
    assert (allies[0].hp, allies[0].hp_max) == (17, 35)
    assert read_aid(allies[0]).winner.caster_id == second.id
    game._aid_elapsed(1, now_round=4851)
    assert (allies[0].hp, allies[0].hp_max) == (12, 30)


def test_latest_equal_short_source_resumes_older_independent_source():
    game, _, allies = arena()
    target = allies[0]
    seed_source(game, target, rank=2, rounds=8, caster="older")
    # Actual source application after a legitimate independent cast plan;
    # a whole no-benefit player cast is separately refused above.
    seed_source(game, target, rank=2, rounds=2, caster="newer")
    assert read_aid(target).winner.caster_id == "newer"
    game._aid_elapsed(2, now_round=52)
    assert read_aid(target).winner.caster_id == "older"
    assert (target.hp, target.hp_max) == (17, 35)


def test_down_zero_hp_recovery_preserves_prone_sleep_drops_and_spent_economy():
    game, caster, allies = arena()
    target = allies[0]
    target.hp = 0
    mark_zero_hp(target)
    target.status_sources.append(dict(spell="sleep", source="other", conditions=["unconscious"], side="ai", rounds=3))
    target.conditions.append("unconscious")
    target.action_available = target.bonus_available = target.reaction_available = False
    target.movement_remaining = 0
    target.death_successes, target.death_failures = 1, 2
    confirm(game, caster, [target])
    assert target.hp == 10 and "downed" not in target.conditions
    assert "prone" in target.conditions and "unconscious" in target.conditions
    assert target.dropped_weapon and target.movement_remaining == 0
    assert not target.action_available and not target.bonus_available and not target.reaction_available
    assert target.death_successes == target.death_failures == 0
    assert any(e["spell"] == "sleep" for e in target.status_sources)
    assert not any(e["spell"] == "zero_hp" for e in target.status_sources)


def test_aid_does_not_use_disciple_or_chill_touch_regain_block_or_temporary_hp():
    game, caster, allies = arena()
    target = allies[0]
    target.conditions.append("healing_blocked")
    target.temp_hp = 7
    target.hp_max_reduction = 4
    confirm(game, caster, [target])
    assert (target.hp, target.hp_max) == (22, 40)
    assert target.temp_hp == 7 and target.hp_max_reduction == 4
    assert "healing_blocked" in target.conditions


def test_actual_other_healing_caps_at_aided_maximum_then_aggregate_expiry():
    game, caster, allies = arena()
    target = allies[0]
    confirm(game, caster, [target])
    settle(game)
    target.hp = 39
    # Existing real heal consumer uses the active maximum and Life bonus.
    game.apply(EndTurnAction())
    assert game.round_number == 2 and game.active_unit_id == caster.id
    assert caster.action_available and caster.bonus_available
    assert read_aid(target).active_remaining_rounds == 4799
    game.apply(CastAction(unit_id=caster.id, ability_id="cure_wounds", target_id=target.id, slot_level=3))
    assert target.hp == 40
    settle(game)
    game._aid_elapsed(4800, now_round=4850)
    assert (target.hp, target.hp_max) == (30, 30)


def test_maximum_zero_from_expiry_uses_actual_death_cleanup_without_damage_rng():
    game, _, allies = arena()
    target = allies[0]
    seed_source(game, target, rank=3, rounds=1)
    reduce_hp_max(target, 30)  # Real Life Drain boundary: aided maximum now10.
    target.temp_hp = 7
    before = game.rng.getstate()
    game._aid_elapsed(1, now_round=51)
    assert (target.hp, target.hp_max, target.temp_hp) == (0, 0, 0)
    assert target.dead and target.death_round == 51 and target.death_cause == "hp_max_zero"
    assert target.dropped_weapon and "unconscious" in target.conditions
    assert game.rng.getstate() == before
    after = target.model_dump(mode="json")
    game._aid_elapsed(1, now_round=52)
    assert target.model_dump(mode="json") == after


def test_downed_dead_sources_and_caster_loss_all_expire_without_damage_failures():
    game, caster, allies = arena()
    seed_source(game, allies[0], rank=3, rounds=1)
    allies[0].hp = 0
    mark_zero_hp(allies[0])
    allies[0].death_failures = 2
    seed_source(game, allies[1], rank=2, rounds=1)
    allies[1].dead = True
    allies[1].death_round = 42
    allies[1].death_cause = "combat"
    del game.units[caster.id]
    before = game.rng.getstate()
    game._aid_elapsed(1, now_round=51)
    assert allies[0].hp_max == 30 and allies[0].death_failures == 2
    assert allies[1].hp_max == 30 and allies[1].dead and allies[1].death_round == 42
    assert game.rng.getstate() == before


@pytest.mark.parametrize("corruption", ["mirror", "source", "extra"])
def test_corrupt_batch_cast_and_elapsed_preflight_leave_all_bytes_and_rng(corruption):
    game, caster, allies = arena()
    seed_source(game, allies[1], rank=2, rounds=3)
    if corruption == "mirror":
        allies[1].timed_conditions["aid"] = 1
    elif corruption == "source":
        allies[1].spell_modifiers["aid_sources"]["sources"][0]["bonus"] = 6
    else:
        allies[1].spell_modifiers["aid_sources"]["oracle"] = True
    before = snapshot(game)
    with pytest.raises(ValueError):
        confirm(game, caster, allies[:2])
    assert snapshot(game) == before
    with pytest.raises(ValueError):
        game._aid_elapsed(1, now_round=51)
    assert snapshot(game) == before
    with pytest.raises(ValueError):
        validate_aid_units(game.units.values())
    assert snapshot(game) == before


@pytest.mark.parametrize("elapsed", [-1, True, 1.5, "1"])
def test_closed_elapsed_admission_preserves_rng_and_sources(elapsed):
    game, _, allies = arena()
    seed_source(game, allies[0], rank=2, rounds=3)
    before = snapshot(game)
    with pytest.raises(ValueError):
        game._aid_elapsed(elapsed)
    assert snapshot(game) == before


def test_legacy_import_consumed_once_unrelated_spell_modifiers_and_json_durability():
    game, caster, allies = arena()
    target = allies[0]
    target.hp, target.hp_max = 17, 35
    target.feature_uses["aid_bonus"] = 5
    target.timed_conditions["aid"] = 1
    target.spell_modifiers["aid"] = {"duration_mult": 2, "effective_rank": 2}
    confirm(game, caster, [target])
    ledger = read_aid(target)
    assert len(ledger.sources) == 2 and ledger.sources[0].provenance == "legacy_import"
    assert ledger.sources[0].caster_id is None
    assert target.spell_modifiers["aid"] == {"duration_mult": 2, "effective_rank": 2}
    loaded = Unit.model_validate_json(target.model_dump_json())
    assert read_aid(loaded) == ledger
    assert loaded.spell_modifiers["aid_sources"] is not target.spell_modifiers["aid_sources"]
    game._aid_elapsed(1, now_round=51)
    assert len(read_aid(target).sources) == 1
    assert read_aid(target).next_serial == 3
