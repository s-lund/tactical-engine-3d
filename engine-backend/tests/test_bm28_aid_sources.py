"""Aid107/Combining106/Hit Point Maximum of 0 (17), SRD_CC_v5.2.pdf; NOTICE.

Meaningful pure-planner checks on real Unit bags. Fixture projection below is
explicitly test setup, not a gameplay application/expiry/persistence consumer.
"""

from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from models import Unit, Vec3
from srd.c5_aid import AidLedger, AidPlan, AidSource, plan_aid_cast, plan_aid_elapsed, read_aid


def recipient(**changes):
    fields = dict(id="ada", name="Ada", kind="fighter", controller="player",
                  position=Vec3(x=1, y=1), hp=17, hp_max=30,
                  feature_uses={"second_wind": 1}, timed_conditions={"bless": 4},
                  spell_modifiers={"aid": {"duration_mult": 2}},
                  conditions=["prone"], death_successes=1, death_failures=2,
                  spell_slots_3=1, spell_slots_3_max=2, dropped_weapon=True,
                  hp_max_reduction=3)
    fields.update(changes)
    return Unit(**fields)


def source(serial, rank, rounds, caster="dawn"):
    return dict(serial=serial, caster_id=caster, provenance="cast",
                effective_rank=rank, bonus=5 * (rank - 1), remaining_rounds=rounds)


def with_ledger(*sources, hp=17, hp_max=30, next_serial=None):
    ledger = AidLedger(next_serial=next_serial or max((s["serial"] for s in sources), default=0) + 1,
                       sources=list(sources))
    unit = recipient(hp=hp, hp_max=hp_max)
    unit.spell_modifiers["aid_sources"] = ledger.model_dump(mode="json")
    if ledger.winner is not None:
        unit.feature_uses["aid_bonus"] = ledger.active_bonus
        unit.timed_conditions["aid"] = ledger.active_remaining_rounds
    return unit


def projected_fixture(unit, plan):
    """Prepare a subsequent planner input; deliberately not a runtime hook."""
    output = unit.model_copy(deep=True)
    output.hp, output.hp_max = plan.hp, plan.hp_max
    output.spell_modifiers["aid_sources"] = plan.ledger.model_dump(mode="json")
    output.feature_uses.pop("aid_bonus", None)
    output.timed_conditions.pop("aid", None)
    if plan.new_bonus:
        output.feature_uses["aid_bonus"] = plan.new_bonus
        output.timed_conditions["aid"] = plan.active_remaining_rounds
    return output


@pytest.mark.parametrize("rank,bonus", [(2, 5), (3, 10), (5, 20), (9, 40)])
def test_source_relation_and_actual_current_maximum_delta(rank, bonus):
    unit = recipient()
    before = unit.model_dump(mode="json")
    plan = plan_aid_cast(unit, caster_id="dawn", effective_rank=rank, duration_rounds=4800)
    assert (plan.old_bonus, plan.new_bonus, plan.hp, plan.hp_max) == (0, bonus, 17 + bonus, 30 + bonus)
    assert plan.beneficial and plan.active_remaining_rounds == 4800
    assert plan.ledger.sources[0].caster_id == "dawn"
    assert plan.ledger.sources[0].provenance == "cast"
    assert unit.model_dump(mode="json") == before


def test_weaker_cast_outlasts_stronger_and_resumes_without_fresh_healing():
    unit = with_ledger(source(1, 3, 3), hp=19, hp_max=40)
    weaker = plan_aid_cast(unit, caster_id="another-cleric", effective_rank=2, duration_rounds=9)
    assert weaker.beneficial
    assert (weaker.hp, weaker.hp_max, weaker.new_bonus) == (19, 40, 10)
    assert [(s.serial, s.caster_id) for s in weaker.ledger.sources] == [(1, "dawn"), (2, "another-cleric")]
    unit = projected_fixture(unit, weaker)
    # Simulate intervening ordinary damage in the planner's real Unit input.
    unit.hp = 8
    resumed = plan_aid_elapsed(unit, elapsed_rounds=3)
    assert (resumed.old_bonus, resumed.new_bonus, resumed.hp, resumed.hp_max) == (10, 5, 3, 35)
    assert resumed.active_remaining_rounds == 6
    assert resumed.ledger.sources[0].caster_id == "another-cleric"
    expired = plan_aid_elapsed(projected_fixture(unit, resumed), elapsed_rounds=6)
    assert (expired.hp, expired.hp_max, expired.new_bonus) == (0, 30, 0)
    assert expired.ledger.sources == () and expired.ledger.next_serial == 3


def test_older_weaker_resumes_after_new_stronger_expires():
    unit = with_ledger(source(4, 2, 12), hp=22, hp_max=35, next_serial=5)
    stronger = plan_aid_cast(unit, caster_id="ember", effective_rank=3, duration_rounds=2)
    assert (stronger.hp, stronger.hp_max) == (27, 40)
    resumed = plan_aid_elapsed(projected_fixture(unit, stronger), elapsed_rounds=2)
    assert (resumed.hp, resumed.hp_max, resumed.new_bonus) == (22, 35, 5)
    assert resumed.ledger.winner.serial == 4 and resumed.active_remaining_rounds == 10


def test_equal_renewal_is_no_healing_and_latest_cast_wins_then_older_can_resume():
    unit = with_ledger(source(2, 3, 10), hp=8, hp_max=40, next_serial=3)
    shorter = plan_aid_cast(unit, caster_id="ember", effective_rank=3, duration_rounds=4)
    assert not shorter.beneficial
    assert (shorter.hp, shorter.hp_max) == (8, 40)
    assert shorter.ledger.winner.serial == 3 and shorter.active_remaining_rounds == 4
    resumed = plan_aid_elapsed(projected_fixture(unit, shorter), elapsed_rounds=4)
    assert (resumed.hp, resumed.hp_max) == (8, 40)
    assert resumed.ledger.winner.serial == 2 and resumed.active_remaining_rounds == 6
    longer = plan_aid_cast(unit, caster_id="ember", effective_rank=3, duration_rounds=11)
    assert longer.beneficial and (longer.hp, longer.hp_max) == (8, 40)


@pytest.mark.parametrize("rank,duration,expected", [
    (2, 2, False), (2, 3, False), (2, 8, False), (2, 9, True),
    (3, 2, False), (3, 3, False), (3, 4, True), (4, 1, True),
])
def test_future_benefit_envelope_considers_every_potency_and_duration(rank, duration, expected):
    unit = with_ledger(source(1, 3, 3), source(2, 2, 8), hp=20, hp_max=40)
    plan = plan_aid_cast(unit, caster_id="caster", effective_rank=rank, duration_rounds=duration)
    assert plan.beneficial is expected
    assert len(plan.ledger.sources) == 3
    # The batch consumer decides refusal/spending; the planner has not edited it.
    assert len(read_aid(unit).sources) == 2 and unit.spell_slots_3 == 1


def test_elapsed_decrements_all_sources_and_expiration_order_is_not_array_order():
    unit = with_ledger(source(3, 2, 9), source(1, 3, 4), source(2, 2, 6), hp=21, hp_max=40)
    plan = plan_aid_elapsed(unit, elapsed_rounds=2)
    assert [(s.serial, s.remaining_rounds) for s in plan.ledger.sources] == [(3, 7), (1, 2), (2, 4)]
    assert plan.ledger.winner.serial == 1 and not plan.beneficial
    last = plan_aid_elapsed(projected_fixture(unit, plan), elapsed_rounds=20)
    assert last.ledger.sources == () and last.ledger.next_serial == 4
    assert (last.hp, last.hp_max) == (11, 30)


def test_source_caster_is_provenance_not_concentration_or_liveness_dependency():
    unit = with_ledger(source(1, 2, 10, caster="dead-or-missing-actor"), hp=22, hp_max=35)
    plan = plan_aid_elapsed(unit, elapsed_rounds=1)
    assert plan.ledger.sources[0].caster_id == "dead-or-missing-actor"
    assert (plan.hp, plan.hp_max) == (22, 35)


def test_legacy_import_is_owner_unknown_deterministic_and_does_not_write_or_reimport():
    unit = recipient(feature_uses={"aid_bonus": 10, "second_wind": 1},
                     timed_conditions={"aid": 12, "bless": 4}, hp=27, hp_max=40,
                     timed_condition_sources={"aid": "unreliable-historical-caster"})
    before = unit.model_dump(mode="json")
    first = read_aid(unit)
    assert first == read_aid(unit)
    assert first.sources[0] == AidSource(serial=1, caster_id=None, provenance="legacy_import",
                                       effective_rank=3, bonus=10, remaining_rounds=12)
    assert unit.model_dump(mode="json") == before and "aid_sources" not in unit.spell_modifiers
    plan = plan_aid_cast(unit, caster_id="new-caster", effective_rank=2, duration_rounds=20)
    represented = projected_fixture(unit, plan)
    assert len(read_aid(represented).sources) == 2
    assert read_aid(represented).next_serial == 3
    assert read_aid(represented).sources[0].caster_id is None


def test_ledger_serials_survive_full_expiry_and_next_cast_and_json_roundtrip():
    unit = with_ledger(source(7, 2, 1), hp=22, hp_max=35, next_serial=8)
    expired = plan_aid_elapsed(unit, elapsed_rounds=1)
    next_input = projected_fixture(unit, expired)
    roundtrip = Unit.model_validate(json.loads(next_input.model_dump_json()))
    cast = plan_aid_cast(roundtrip, caster_id="dawn", effective_rank=2, duration_rounds=4)
    assert cast.ledger.sources[0].serial == 8 and cast.ledger.next_serial == 9
    assert cast.ledger.sources[0].provenance == "cast"


def test_closed_frozen_deep_carrier_and_output_have_no_mutable_aliases():
    unit = with_ledger(source(1, 2, 4), hp=22, hp_max=35)
    carrier = unit.spell_modifiers["aid_sources"]
    ledger = read_aid(unit)
    carrier["sources"][0]["remaining_rounds"] = 999
    assert ledger.sources[0].remaining_rounds == 4
    with pytest.raises(ValidationError):
        ledger.next_serial = 200
    with pytest.raises(ValidationError):
        ledger.sources[0].remaining_rounds = 99
    dumped = ledger.model_dump(mode="json")
    dumped["sources"][0]["caster_id"] = "wrong"
    assert ledger.sources[0].caster_id == "dawn"


@pytest.mark.parametrize("change", [
    {"serial": True}, {"serial": "1"}, {"serial": 0},
    {"effective_rank": True}, {"effective_rank": 1}, {"effective_rank": 10},
    {"effective_rank": 3.0}, {"bonus": 10}, {"bonus": "5"},
    {"remaining_rounds": False}, {"remaining_rounds": 0}, {"remaining_rounds": -1},
    {"remaining_rounds": 1.0}, {"remaining_rounds": "1"},
    {"caster_id": None}, {"caster_id": "  "}, {"caster_id": 42},
    {"provenance": "guessed"}, {"provenance": "legacy_import"},
    {"unexpected": 1},
])
def test_closed_source_rejects_invalid_types_relation_and_provenance(change):
    fields = source(1, 2, 3)
    fields.update(change)
    with pytest.raises(ValueError):
        AidSource.model_validate(fields)


@pytest.mark.parametrize("carrier", [
    None, [], {"next_serial": True, "sources": []},
    {"next_serial": "2", "sources": []}, {"next_serial": 0, "sources": []},
    {"next_serial": 2, "sources": "bad"}, {"next_serial": 2, "sources": None},
    {"next_serial": 2, "sources": ()}, {"next_serial": 2, "sources": [5]},
    {"next_serial": 1, "sources": [source(1, 2, 3)]},
    {"next_serial": 2, "sources": [source(1, 2, 3), source(1, 2, 3)]},
    {"next_serial": 2, "sources": [], "extra": "bad"},
])
def test_corrupt_carrier_refuses_read_cast_and_elapsed_before_any_input_mutation(carrier):
    unit = recipient()
    unit.spell_modifiers["aid_sources"] = carrier
    before = deepcopy(unit.__dict__)
    calls = [lambda: read_aid(unit),
             lambda: plan_aid_cast(unit, caster_id="dawn", effective_rank=2, duration_rounds=4),
             lambda: plan_aid_elapsed(unit, elapsed_rounds=1)]
    for call in calls:
        with pytest.raises(ValueError):
            call()
        assert unit.__dict__ == before


@pytest.mark.parametrize("bonus,rounds", [(5, 0), (0, 1), (-5, 3), (4, 3),
                                        (True, 3), (5, False), ("5", 3), (5, "3"),
                                        (5, 3.0), (45, 3)])
def test_invalid_legacy_mirrors_refuse_without_coercion_or_invented_owner(bonus, rounds):
    unit = recipient()
    unit.feature_uses["aid_bonus"] = bonus
    unit.timed_conditions["aid"] = rounds
    with pytest.raises(ValueError):
        read_aid(unit)


@pytest.mark.parametrize("key,value", [("bonus", 0), ("bonus", 10), ("rounds", 0), ("rounds", 6)])
def test_existing_carrier_requires_exact_winning_mirrors(key, value):
    unit = with_ledger(source(1, 2, 4), hp=22, hp_max=35)
    if key == "bonus":
        unit.feature_uses["aid_bonus"] = value
    else:
        unit.timed_conditions["aid"] = value
    with pytest.raises(ValueError):
        read_aid(unit)


def test_present_empty_carrier_cannot_reimport_stale_legacy_bonus():
    unit = recipient(feature_uses={"aid_bonus": 5}, timed_conditions={"aid": 4})
    unit.spell_modifiers["aid_sources"] = {"next_serial": 5, "sources": []}
    with pytest.raises(ValueError, match="disagree"):
        read_aid(unit)


@pytest.mark.parametrize("zero_keys", [False, True])
def test_inactive_absent_or_strict_zero_mirrors_are_valid(zero_keys):
    unit = recipient()
    if zero_keys:
        unit.feature_uses["aid_bonus"] = 0
        unit.timed_conditions["aid"] = 0
    assert read_aid(unit) == AidLedger(next_serial=1, sources=())


@pytest.mark.parametrize("rank,duration,caster", [(True, 4, "dawn"), ("2", 4, "dawn"),
    (1, 4, "dawn"), (10, 4, "dawn"), (2, True, "dawn"), (2, 0, "dawn"),
    (2, 1.0, "dawn"), (2, "4", "dawn"), (2, 4, None), (2, 4, " ")])
def test_invalid_actual_cast_inputs_refuse_before_unit_resource_changes(rank, duration, caster):
    unit = recipient()
    before = unit.model_dump(mode="json")
    with pytest.raises(ValueError):
        plan_aid_cast(unit, caster_id=caster, effective_rank=rank, duration_rounds=duration)
    assert unit.model_dump(mode="json") == before


@pytest.mark.parametrize("elapsed", [True, False, -1, "1", 1.0, None])
def test_elapsed_time_must_be_actual_strict_nonnegative_integer(elapsed):
    unit = recipient()
    with pytest.raises(ValueError):
        plan_aid_elapsed(unit, elapsed_rounds=elapsed)


def test_zero_elapsed_is_identity_and_unrelated_represented_resources_remain_untouched():
    unit = with_ledger(source(1, 3, 4), source(2, 2, 10), hp=22, hp_max=40)
    before = unit.model_dump(mode="json")
    plan = plan_aid_elapsed(unit, elapsed_rounds=0)
    assert plan.ledger == read_aid(unit) and (plan.hp, plan.hp_max) == (22, 40)
    assert unit.model_dump(mode="json") == before
    assert unit.spell_modifiers["aid"] == {"duration_mult": 2}
    assert unit.hp_max_reduction == 3 and unit.conditions == ["prone"]
    assert unit.dropped_weapon and unit.spell_slots_3 == 1


def test_maximum_zero_and_current_zero_are_plans_not_death_or_revival_hooks():
    unit = with_ledger(source(1, 3, 4), hp=4, hp_max=8)
    before = unit.model_dump(mode="json")
    plan = plan_aid_elapsed(unit, elapsed_rounds=4)
    assert (plan.hp, plan.hp_max) == (0, 0)
    assert not unit.dead and unit.death_cause == "unknown"
    assert unit.model_dump(mode="json") == before
    # The underlying maximum may be below the Aid bonus after actual life drain.
    # Root applies the actual Hit Point Maximum of 0 death/provenance rule once.
    low = with_ledger(source(1, 2, 2), hp=2, hp_max=35)
    zero = plan_aid_elapsed(low, elapsed_rounds=2)
    assert (zero.hp, zero.hp_max) == (0, 30) and low.hp == 2


def test_dead_cast_refuses_and_elapsed_never_mutates_death_or_recovers_actor():
    unit = with_ledger(source(1, 2, 2), hp=0, hp_max=35)
    unit.dead = True
    unit.death_cause = "combat"
    unit.death_round = 42
    before = unit.model_dump(mode="json")
    with pytest.raises(ValueError, match="dead"):
        plan_aid_cast(unit, caster_id="dawn", effective_rank=3, duration_rounds=4)
    plan = plan_aid_elapsed(unit, elapsed_rounds=2)
    assert (plan.hp, plan.hp_max) == (0, 30)
    assert unit.model_dump(mode="json") == before


@pytest.mark.parametrize("field,value", [("hp", True), ("hp", -1), ("hp", 1.0),
                                        ("hp_max", "30"), ("hp_max", -1), ("hp", 31)])
def test_invalid_current_hp_refuses_projection_without_repairing_unit(field, value):
    unit = recipient()
    setattr(unit, field, value)
    before = deepcopy(unit.__dict__)
    with pytest.raises(ValueError):
        plan_aid_cast(unit, caster_id="dawn", effective_rank=2, duration_rounds=4)
    assert unit.__dict__ == before


def test_plan_itself_is_closed_strict_and_consistent_with_its_ledger():
    plan = plan_aid_cast(recipient(), caster_id="dawn", effective_rank=2, duration_rounds=4)
    fields = plan.model_dump(mode="python")
    for change in ({"new_bonus": 10}, {"old_bonus": 3}, {"hp": 100},
                   {"beneficial": 1}, {"extra": 1}):
        with pytest.raises(ValueError):
            AidPlan.model_validate({**fields, **change})
    with pytest.raises(ValidationError):
        plan.hp = 200


@pytest.mark.parametrize("missing", ["serial", "caster_id", "provenance", "effective_rank", "bonus", "remaining_rounds"])
def test_every_stored_source_field_is_required_without_guessed_defaults(missing):
    unit = with_ledger(source(1, 2, 4), hp=22, hp_max=35)
    del unit.spell_modifiers["aid_sources"]["sources"][0][missing]
    with pytest.raises(ValueError):
        read_aid(unit)


def test_existing_maximum_zero_cannot_be_revived_through_stale_dead_flag():
    unit = recipient(hp=0, hp_max=0, dead=False)
    before = unit.model_dump(mode="json")
    with pytest.raises(ValueError, match="maximum HP zero"):
        plan_aid_cast(unit, caster_id="dawn", effective_rank=2, duration_rounds=4)
    assert unit.model_dump(mode="json") == before


def test_zero_current_hp_with_positive_maximum_can_gain_aid_without_helper_status_cleanup():
    unit = recipient(hp=0, hp_max=30, conditions=["unconscious", "prone"])
    plan = plan_aid_cast(unit, caster_id="dawn", effective_rank=2, duration_rounds=4)
    assert (plan.hp, plan.hp_max) == (5, 35)
    assert unit.hp == 0 and unit.conditions == ["unconscious", "prone"]
    assert (unit.death_successes, unit.death_failures) == (1, 2)
