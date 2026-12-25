"""Sourced caster choice consumers, rules/SRD_CC_v5.2.pdf Sear37/Burst163.

Real optional-choice/Dice/Unit protocol and actual generic typed harm are used.
Ordinary GameSession early-dispatch/replay tests follow root's actual shared
hook release; these direct checks do not pretend the original MRO is wired.
"""
import pytest

from game_c5_casters import C5CasterMixin
from models import CastAction, DecideAction, EndTurnAction, Vec2, Vec3
from srd.abilities import get_ability
from srd.dice import Dice, ScriptedRng
from tactical_checks import AwaitCheck, _checks
from test_bm28_l2_consumers import arena


def burst_faces(actor, original, rolls, answers):
    """Run the real choice protocol while restoring original RNG per replay."""
    recorded = []
    for _ in range(len(answers) + 1):
        rng = ScriptedRng(rolls)
        token = _checks.set({"answers": recorded, "index": 0})
        try:
            result = C5CasterMixin._c5_burst_damage_faces(None, actor,
                get_ability("sorcerous_burst"), faces=original,die=8,dice=Dice(rng),hit=True)
            return result, rng._rolls, len(recorded)
        except AwaitCheck as choice:
            assert choice.kind == "c5_burst_extra"
            recorded.append((choice.result, (answers[len(recorded)], {})))
        finally:
            _checks.reset(token)
    raise AssertionError("Burst did not finish with the supplied answers.")


@pytest.mark.parametrize("original,rolls,answers,expected", [
    ([8,1],[2],["use"],[8,1,2]),  # Source any eight; last original is not eight.
    ([8,8],[2,3],["use","use"],[8,8,2,3]),
    ([8,1],[8,8,7],["use","use","use"],[8,1,8,8,7]),
    ([8,8,8,8],[1,2,3],["use","use","use"],[8,8,8,8,1,2,3]),
    ([8,4],[],["skip"],[8,4]),
    ([8,4],[8],["use","skip"],[8,4,8]),
    ([7,7],[],[],[7,7])])
def test_burst_every_original_or_extra_eight_one_cast_cap_skip_and_no_mutation(
        original,rolls,answers,expected):
    _, actor, _ = arena()
    before = actor.model_dump(mode="json")
    result, remaining, _ = burst_faces(actor, original, rolls, answers)
    assert result == expected and not remaining
    assert actor.model_dump(mode="json") == before
    assert original == expected[:len(original)]


@pytest.mark.parametrize("casting,score,cap", [("charisma",8,0),("charisma",10,0),("wisdom",12,1)])
def test_burst_cap_uses_actual_casting_ability_not_minimum_one_or_charisma(casting,score,cap):
    _, actor, _ = arena()
    actor.spellcasting_ability = casting
    setattr(actor, casting, score)
    result, remaining, count = burst_faces(actor,[8,8],[1] * cap,["use"] * cap)
    assert result == [8,8] + [1] * cap and count == cap and not remaining


def test_burst_ai_optional_skip_and_other_spell_scope():
    _, actor, _ = arena()
    actor.controller = "ai"
    dice = Dice(ScriptedRng([]))
    assert C5CasterMixin._c5_burst_damage_faces(None,actor,get_ability("sorcerous_burst"),
        faces=[8,8],die=8,dice=dice,hit=True) == [8,8]
    assert C5CasterMixin._c5_burst_damage_faces(None,actor,get_ability("fire_bolt"),
        faces=[8,8],die=10,dice=dice,hit=True) == [8,8]


@pytest.mark.parametrize("faces,die,hit", [([9],8,True),([True],8,True),([0],8,True),([8],6,True),([8],8,1)])
def test_burst_bad_hit_faces_refuse_before_any_roll(faces,die,hit):
    _, actor, _ = arena()
    with pytest.raises(ValueError):
        C5CasterMixin._c5_burst_damage_faces(None,actor,get_ability("sorcerous_burst"),
            faces=faces,die=die,dice=Dice(ScriptedRng([])),hit=hit)


def test_burst_stale_answer_is_rejected_before_extra_roll():
    game, actor, _ = arena()
    token = _checks.set({"host":game,"answers":[],"index":0})
    try:
        with pytest.raises(AwaitCheck) as found:
            C5CasterMixin._c5_burst_damage_faces(None,actor,get_ability("sorcerous_burst"),
                faces=[8,1],die=8,dice=Dice(ScriptedRng([])),hit=True)
    finally:
        _checks.reset(token)
    token = _checks.set({"answers":[(found.value.result,("use",{}))],"index":0})
    try:
        with pytest.raises(ValueError,match="changed"):
            C5CasterMixin._c5_burst_damage_faces(None,actor,get_ability("sorcerous_burst"),
                faces=[8,2],die=8,dice=Dice(ScriptedRng([])),hit=True)
    finally:
        _checks.reset(token)


def test_burst_type_choice_precedes_actual_attack_and_cost():
    game, actor, enemy = arena()
    before = actor.model_dump(mode="json"), enemy.hp, list(game.rng._rolls)
    token = _checks.set({"host":game,"answers":[],"index":0})
    try:
        with pytest.raises(AwaitCheck) as found:
            C5CasterMixin._resolve_c5_caster_ability(game,actor,get_ability("sorcerous_burst"),[enemy])
        assert found.value.kind == "c5_burst_type"
        assert [option.id for option in found.value.options] == ["acid","cold","fire","lightning","poison","psychic","thunder"]
    finally:
        _checks.reset(token)
    assert (actor.model_dump(mode="json"),enemy.hp,list(game.rng._rolls)) == before


@pytest.mark.parametrize("kind", ["acid","cold","fire","lightning","poison","psychic","thunder"])
def test_burst_selected_type_reaches_real_generic_typed_harm(kind):
    game, actor, enemy = arena(rolls=[15,6])
    actor.class_level = 4  # Type-only check; root L5 original-count wiring is pending.
    actor.feature_uses["sorcery_points"] = 4
    enemy.damage_resistances = [kind]
    ability = get_ability("sorcerous_burst")
    token = _checks.set({"host":game,"answers":[],"index":0})
    try:
        with pytest.raises(AwaitCheck) as found:
            C5CasterMixin._resolve_c5_caster_ability(game,actor,ability,[enemy])
    finally:
        _checks.reset(token)
    token = _checks.set({"host":game,"answers":[(found.value.result,(kind,{}))],"index":0})
    try:
        C5CasterMixin._resolve_c5_caster_ability(game,actor,ability,[enemy])
    finally:
        _checks.reset(token)
    assert enemy.hp == 197 and not actor.action_available and game.rng._rolls == []


def test_burst_type_skip_cancels_before_cost_and_unrelated_dispatch_falls_through():
    game, actor, enemy = arena(rolls=[15,6])
    before = actor.model_dump(mode="json"),enemy.hp,list(game.rng._rolls)
    C5CasterMixin._resolve_c5_caster_ability(game,actor,get_ability("sorcerous_burst"),[enemy])
    assert (actor.model_dump(mode="json"),enemy.hp,list(game.rng._rolls)) == before
    assert C5CasterMixin._resolve_c5_caster_ability(game,actor,get_ability("fire_bolt"),[enemy]) is None


def test_sear_offer_precedes_original_saves_spend_and_typed_harm():
    game, actor, enemy = arena("cleric")
    enemy.creature_type = "undead"
    before = actor.model_dump(mode="json"),enemy.model_dump(mode="json"),list(game.rng._rolls)
    token = _checks.set({"host":game,"answers":[],"index":0})
    try:
        with pytest.raises(AwaitCheck) as found:
            C5CasterMixin._resolve_c5_caster_ability(game,actor,get_ability("turn_undead"),[enemy])
        assert found.value.kind == "c5_sear"
        assert [option.id for option in found.value.options] == ["use"]
    finally:
        _checks.reset(token)
    assert (actor.model_dump(mode="json"),enemy.model_dump(mode="json"),list(game.rng._rolls)) == before


def test_sear_skip_completes_actual_turn_without_extra_dice():
    game, actor, enemy = arena("cleric",rolls=[1])
    enemy.creature_type = "undead"
    C5CasterMixin._resolve_c5_caster_ability(game,actor,get_ability("turn_undead"),[enemy])
    assert enemy.hp == 200 and "turn_undead" in enemy.timed_conditions
    assert "incapacitated" in enemy.conditions and "frightened" in enemy.conditions
    assert actor.feature_uses["channel_divinity"] == 1 and not actor.action_available
    assert game.rng._rolls == []


def answer(game, option):
    return game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=option))


def test_ordinary_sear_common_original_failures_use_preserves_turn_and_other_harm_ends_it():
    game, actor, first = arena("cleric", rolls=[1,1,20,2,3,4])
    first.creature_type = "undead"
    second = first.model_copy(deep=True, update={"id":"second","position":Vec3(x=6,y=6,z=0)})
    second.damage_resistances = ["radiant"]
    second.condition_immunities = ["frightened"]
    success = first.model_copy(deep=True, update={"id":"success","position":Vec3(x=4,y=6,z=0)})
    game.units.update({second.id:second, success.id:success})
    game.apply(CastAction(unit_id=actor.id,ability_id="turn_undead",
        target_ids=[first.id,second.id,success.id],confirm=True))
    assert game.pending_decision.label == "Sear Undead"
    assert game.units[actor.id].feature_uses["channel_divinity"] == 2
    assert all(game.units[key].hp == 200 for key in (first.id,second.id,success.id))
    assert game.rng._rolls == [1,1,20,2,3,4]
    answer(game,"use")
    actor, first, second, success = [game.units[key] for key in (actor.id,first.id,second.id,success.id)]
    assert (first.hp,second.hp,success.hp) == (191,196,200)
    assert actor.feature_uses["channel_divinity"] == 1 and not actor.action_available
    assert "turn_undead" in first.timed_conditions and "turn_undead" in second.timed_conditions
    assert "frightened" not in second.conditions and "incapacitated" in second.conditions
    assert "turn_undead" not in success.timed_conditions
    damage = [row for row in game.combat_log if row.attack_name == "Sear Undead"]
    assert [row.damage_faces for row in damage] == [[2,3,4],[2,3,4]]
    assert not game.rng._rolls and not game.pending_decision
    game._hurt(first,1,Dice(game.rng),damage_type="fire",source=actor,spell="fire_bolt")
    assert "turn_undead" not in first.timed_conditions
    assert "turn_undead" in second.timed_conditions


def test_ordinary_sear_skip_refresh_and_stale_decision_are_atomic():
    game, actor, enemy = arena("cleric",rolls=[1])
    enemy.creature_type = "undead"
    state = game.apply(CastAction(unit_id=actor.id,ability_id="turn_undead",
        target_ids=[enemy.id],confirm=True))
    decision_id = state.pending_decision.id
    assert game.to_state().pending_decision.id == decision_id
    before = {key:unit.model_dump(mode="json") for key,unit in game.units.items()}
    with pytest.raises(ValueError):
        game.apply(EndTurnAction())
    assert {key:unit.model_dump(mode="json") for key,unit in game.units.items()} == before
    answer(game,"skip")
    assert game.units[enemy.id].hp == 200 and "turn_undead" in game.units[enemy.id].timed_conditions
    assert game.units[actor.id].feature_uses["channel_divinity"] == 1
    final = {key:unit.model_dump(mode="json") for key,unit in game.units.items()}
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=decision_id,option_id="use"))
    assert {key:unit.model_dump(mode="json") for key,unit in game.units.items()} == final
    assert not game.rng._rolls


@pytest.mark.parametrize("critical,original,extras", [(False,[8,1],[8,8,2]),(True,[8,1,2,3],[4])])
def test_ordinary_burst_any_original_eight_once_scaling_crit_and_extra_cap(critical,original,extras):
    game, actor, enemy = arena(rolls=[20 if critical else 15,*original,*extras])
    game.apply(CastAction(unit_id=actor.id,ability_id="sorcerous_burst",target_id=enemy.id))
    assert game.pending_decision.label == "Sorcerous Burst" and game.rng._rolls[0] == (20 if critical else 15)
    assert game.units[actor.id].action_available
    answer(game,"psychic")
    assert game.pending_decision and "Damage dice" in game.pending_decision.detail
    assert game.units[enemy.id].hp == 200 and game.units[actor.id].action_available
    for _ in extras:
        answer(game,"use")
    actor,enemy = game.units[actor.id],game.units[enemy.id]
    faces = original + extras
    assert enemy.hp == 200-sum(faces) and not actor.action_available
    assert actor.feature_uses["sorcery_points"] == 5 and actor.spell_slots_3 == 2
    row = next(row for row in reversed(game.combat_log) if row.kind == "damage")
    assert row.damage_faces == faces and row.critical == critical
    assert not game.pending_decision and not game.rng._rolls


def test_ordinary_burst_extra_skip_retains_rolled_damage_and_type_skip_cancels():
    game, actor, enemy = arena(rolls=[15,8,1,7])
    game.apply(CastAction(unit_id=actor.id,ability_id="sorcerous_burst",target_id=enemy.id))
    answer(game,"skip")
    assert game.units[actor.id].action_available and game.units[enemy.id].hp == 200
    assert game.rng._rolls == [15,8,1,7]
    game.apply(CastAction(unit_id=actor.id,ability_id="sorcerous_burst",target_id=enemy.id))
    answer(game,"cold")
    pending = game.pending_decision.id
    assert game.to_state().pending_decision.id == pending
    answer(game,"skip")
    assert game.units[enemy.id].hp == 191 and not game.units[actor.id].action_available
    assert game.rng._rolls == [7]


@pytest.mark.parametrize("spell,die,close", [
    ("fire_bolt",10,False),("chill_touch",10,True),
    ("poison_spray",12,False),("ray_of_frost",8,False),
    ("shocking_grasp",8,True)])
@pytest.mark.parametrize("critical", [False,True])
def test_ordinary_named_cantrips_once_original_count_before_critical(spell,die,close,critical):
    count = 4 if critical else 2
    game, actor, enemy = arena(rolls=[20 if critical else 15] + [1]*count)
    actor.granted_abilities = [spell]
    if close:
        enemy.position = Vec3(x=5,y=9,z=0)
    game.apply(CastAction(unit_id=actor.id,ability_id=spell,target_id=enemy.id))
    row = next(row for row in reversed(game.combat_log) if row.kind == "damage")
    assert row.damage_faces == [1]*count and row.critical == critical
    assert game.units[enemy.id].hp == 200-count and not game.rng._rolls
    if spell == "chill_touch":
        assert "healing_blocked" in game.units[enemy.id].conditions
    elif spell == "ray_of_frost":
        assert "frost_slow" in game.units[enemy.id].conditions
    elif spell == "shocking_grasp":
        assert "no_opportunity" in game.units[enemy.id].conditions
        assert game.units[enemy.id].reaction_available


def test_ordinary_sacred_flame_original_two_d8_failed_save():
    game, actor, enemy = arena("cleric",rolls=[1,2,3])
    actor.granted_abilities = ["sacred_flame"]
    game.apply(CastAction(unit_id=actor.id,ability_id="sacred_flame",target_id=enemy.id))
    assert game.units[enemy.id].hp == 195 and not game.rng._rolls


def test_ordinary_acid_splash_original_two_d6_common_area_roll():
    game, actor, enemy = arena(rolls=[2,3,1,1])
    actor.granted_abilities = ["acid_splash"]
    second = enemy.model_copy(deep=True,update={"id":"second","position":Vec3(x=6,y=6,z=0)})
    game.units[second.id] = second
    game.apply(CastAction(unit_id=actor.id,ability_id="acid_splash",target=Vec2(x=5,y=6)))
    assert game.units[actor.id].action_available and game.rng._rolls == [2,3,1,1]
    game.apply(CastAction(unit_id=actor.id,ability_id="acid_splash",confirm=True))
    assert game.units[enemy.id].hp == game.units[second.id].hp == 195
    assert not game.rng._rolls and not game.units[actor.id].action_available


@pytest.mark.parametrize("original,reroll,extra,expected", [
    ([1,1],8,[2],[8,1,2]),([8,1],2,[],[2,1])])
def test_ordinary_burst_permits_use_kept_empowered_faces_and_spends_once(original,reroll,extra,expected):
    game, actor, enemy = arena(rolls=[15,*original,reroll,*extra])
    actor.metamagic_choices = ["empowered"]
    game.apply(CastAction(unit_id=actor.id,ability_id="sorcerous_burst",target_id=enemy.id))
    answer(game,"lightning")
    assert game.pending_decision.label == "Empowered Spell"
    game.apply(DecideAction(decision_id=game.pending_decision.id,
        option_id="use",allocations={"0":1}))
    if extra:
        assert "Damage dice" in game.pending_decision.detail
        assert game.units[enemy.id].hp == 200
        answer(game,"use")
    assert not game.pending_decision and not game.rng._rolls
    assert game.units[actor.id].feature_uses["sorcery_points"] == 4
    assert game.units[enemy.id].hp == 200-sum(expected)
    row = next(row for row in reversed(game.combat_log) if row.kind == "damage")
    assert row.damage_faces == expected


def test_nonplayer_burst_dispatch_preserves_authored_resolver_instead_of_cancel():
    game, actor, enemy = arena(rolls=[15,1,1])
    actor.controller = "ai"
    before = actor.model_dump(mode="json"),list(game.rng._rolls)
    assert C5CasterMixin._resolve_c5_caster_ability(game,actor,
        get_ability("sorcerous_burst"),[enemy]) is None
    assert (actor.model_dump(mode="json"),list(game.rng._rolls)) == before


def test_actual_ai_burst_shield_retains_scaled_original_two_d8_and_existing_fire_policy():
    from tests.test_c2_shield import encounter
    game, defender, caster = encounter([10,1,2])
    caster.class_kit, caster.class_level, caster.proficiency_bonus = "wizard",5,3
    caster.spellcasting_ability, caster.intelligence = "intelligence",16
    caster.position.y = 3
    game._resolve_ability(caster,get_ability("sorcerous_burst"),[defender])
    context = game._decision_data["context"]
    assert (context["damage_dice"],context["damage_die"],
            context["damage_modifier"],context["damage_type"]) == (2,8,0,"fire")
    assert game.rng._rolls == [] and defender.hp == 100
    answer(game,"use_1")
    assert game.units[defender.id].hp == 100 and not game.pending_decision
    assert game.units[defender.id].spell_slots_1 == 9


def test_ordinary_psychic_burst_cannot_spend_or_offer_elemental_transmutation():
    game, actor, enemy = arena(rolls=[15,1,1])
    actor.metamagic_choices = ["transmuted"]
    actor.metamagic_readied = "transmuted"
    game.apply(CastAction(unit_id=actor.id,ability_id="sorcerous_burst",target_id=enemy.id))
    decision = game.pending_decision.id
    before = {key:unit.model_dump(mode="json") for key,unit in game.units.items()}
    with pytest.raises(ValueError,match="elemental"):
        answer(game,"psychic")
    assert game.pending_decision.id == decision
    assert {key:unit.model_dump(mode="json") for key,unit in game.units.items()} == before
    assert game.rng._rolls == [15,1,1]
