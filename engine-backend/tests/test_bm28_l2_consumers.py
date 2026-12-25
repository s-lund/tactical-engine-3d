"""Real L2 consumers: named spells / Font66, rules/SRD_CC_v5.2.pdf; NOTICE.

Direct actual GameSession resolver checks isolate owned upcast mutations from
root's still-pending paid3/catalog admission. They do not certify ordinary UI.
"""
from dataclasses import replace

import pytest

from adventure.resources import recover
from game import GameSession
from models import CastAction, DecideAction, SettleCombatAction, Unit, Vec3
from srd.abilities import get_ability
from srd.dice import ScriptedRng


def arena(kit="sorcerer", rolls=None):
    game = GameSession(rng=ScriptedRng(rolls or [15, 1, 2, 3, 4] * 40))
    actor = Unit(id="caster", name="Caster", kind="fighter", controller="player",
        class_kit=kit, class_level=5,
        subclass="draconic_sorcery" if kit == "sorcerer" else "life_domain",
        position=Vec3(x=5, y=10, z=0), hp=50, hp_max=50, armor_class=16,
        wisdom=16, charisma=16, proficiency_bonus=3,
        spellcasting_ability="charisma" if kit == "sorcerer" else "wisdom",
        spell_slots_1=4, spell_slots_1_max=4, spell_slots_2=3, spell_slots_2_max=3,
        spell_slots_3=2, spell_slots_3_max=2,
        granted_abilities=["fire_bolt", "acid_arrow", "scorching_ray", "flame_blade",
                           "spiritual_weapon", "aid", "turn_undead", "sorcerous_burst"],
        feature_uses={"sorcery_points": 5, "channel_divinity": 2})
    enemy = Unit(id="target", name="Target", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=6, z=0), hp=200, hp_max=200, armor_class=8)
    game.units = {actor.id: actor, enemy.id: enemy}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game._reachable = {}
    game._pending = None
    game._playback_queue = []
    game.selected_unit_id = actor.id
    game.active_side = "player"
    game.clear_combat_log()
    game.to_state()  # Normalize actual source passives before refusal snapshots.
    return game, actor, enemy


def font(mode, rank):
    suffix = "" if rank == 1 else f"_{rank}"
    return replace(get_ability(f"font_{mode}_slot"), id=f"font_{mode}_slot{suffix}")


@pytest.mark.parametrize("rank,cost,minimum", [(1,2,2),(2,3,3),(3,5,5)])
def test_font_exact_cost_bonus_excess_and_real_long_rest(rank, cost, minimum):
    game, actor, _ = arena()
    actor.class_level = max(5, minimum)
    before = getattr(actor, f"spell_slots_{rank}")
    actor.feature_uses["sorcery_points"] = cost
    game._c1_feature(actor, font("create", rank))
    assert actor.feature_uses["sorcery_points"] == 0
    assert getattr(actor, f"spell_slots_{rank}") == before + 1
    assert not actor.bonus_available and actor.action_available and actor.reaction_available
    recover(actor, actor.model_copy(deep=True))
    assert getattr(actor, f"spell_slots_{rank}") == getattr(actor, f"spell_slots_{rank}_max")


def test_font_no_invented_created_slot_cap_and_conversion_no_action():
    game, actor, _ = arena()
    actor.spell_slots_3 = actor.spell_slots_3_max + 4
    game._c1_feature(actor, font("create", 3))
    assert actor.spell_slots_3 == actor.spell_slots_3_max + 5
    actor.action_available = actor.bonus_available = actor.reaction_available = False
    game._c1_feature(actor, font("convert", 3))
    assert actor.spell_slots_3 == actor.spell_slots_3_max + 4
    assert actor.feature_uses["sorcery_points"] == 3
    assert not any((actor.action_available, actor.bonus_available, actor.reaction_available))


@pytest.mark.parametrize("rank", [1,2,3])
def test_font_conversion_exact_source_slot_and_capped_points(rank):
    game, actor, _ = arena()
    actor.feature_uses["sorcery_points"] = 4
    before = [actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3]
    game._c1_feature(actor, font("convert", rank))
    assert actor.feature_uses["sorcery_points"] == 5
    after = [actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3]
    assert after == [amount - (index == rank - 1) for index, amount in enumerate(before)]


@pytest.mark.parametrize("change,mode,rank", [
    ({"class_level":4},"create",3), ({"class_level":2},"create",2),
    ({"class_level":1},"create",1), ({"class_kit":"paladin"},"create",3),
    ({"class_kit":"ranger"},"convert",3), ({"dead":True},"create",3),
    ({"hp":0},"convert",3), ({"conditions":["stunned"]},"create",3),
    ({"bonus_available":False},"create",3), ({"spell_slots_3":0},"convert",3),
    ({"feature_uses":{"sorcery_points":5}},"convert",3),
    ({"feature_uses":{"sorcery_points":4}},"create",3),
    ({"feature_uses":{"sorcery_points":True}},"create",3),
    ({"feature_uses":{}},"create",3)])
def test_font_bad_context_refuses_before_actual_mutation(change, mode, rank):
    game, actor, _ = arena()
    for key, value in change.items():
        setattr(actor, key, value)
    before = actor.model_dump(mode="json")
    with pytest.raises(ValueError):
        game._c1_feature(actor, font(mode, rank))
    assert actor.model_dump(mode="json") == before


def test_scorching_effective_three_four_independent_rays():
    game, actor, enemy = arena(rolls=[15,1,2] * 4)
    game._resolve_scorching_ray(actor, replace(get_ability("scorching_ray"), slot_level=3), enemy)
    assert enemy.hp == 188
    assert game.rng._rolls == []
    assert len([line for line in game.combat_log if line.attack_name == "Scorching Ray" and line.kind == "damage"]) == 4


@pytest.mark.parametrize("critical,initial", [(False,5),(True,10)])
def test_acid_initial_effective_three_and_actual_critical_count(critical, initial):
    game, actor, enemy = arena(rolls=[20 if critical else 15] + [1] * initial)
    game._resolve_acid_arrow(actor, replace(get_ability("acid_arrow"), slot_level=3), enemy)
    assert enemy.hp == 200 - initial
    assert enemy.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3
    assert game.rng._rolls == []


def test_acid_miss_half_initial_only_and_no_later_source():
    game, actor, enemy = arena(rolls=[1,1,1,1,1,1])
    game._resolve_acid_arrow(actor, replace(get_ability("acid_arrow"), slot_level=3), enemy)
    assert enemy.hp == 198
    assert "acid_arrow" not in enemy.timed_conditions
    assert "acid_arrow" not in enemy.timed_spell_modifiers
    assert game.rng._rolls == []


@pytest.mark.parametrize("rank,original_count", [(2,4),(3,5)])
def test_acid_shield_block_retains_original_source_count_and_die(rank, original_count):
    # Actual continuation from the maintained Shield fixture. This diagnostic
    # resolver test includes a real player Reaction against an AI spell attack.
    from tests.test_c2_shield import encounter
    game, defender, caster = encounter([10] + [1] * (2 * original_count))
    caster.class_kit = "wizard"
    caster.spellcasting_ability = "intelligence"
    caster.position.y = 3
    caster.intelligence = 16
    caster.spell_slots_2 = caster.spell_slots_3 = 10
    ability = replace(get_ability("acid_arrow"), slot_level=rank)
    game._resolve_ability(caster, ability, [defender])
    context = game._decision_data["context"]
    assert (context["damage_dice"], context["damage_die"],
            context["damage_modifier"], context["effective_rank"]) == (original_count,4,0,rank)
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use_1"))
    assert defender.hp == 100 - original_count // 2
    assert not game.pending_decision and game.rng._rolls == []
    assert defender.spell_slots_1 == 9 and not defender.reaction_available
    assert getattr(caster, f"spell_slots_{rank}") == 9
    assert "acid_arrow" not in defender.timed_conditions


def test_acid_shield_then_real_seeking_replay_retains_paid_three_and_critical_ten_d4():
    # Both player-owned diagnostic actors permit actual optional Reaction and
    # Metamagic choices. Direct spell resolution avoids friendly-target admission;
    # the decision actions and replay use the real server continuation.
    from tests.test_c2_shield import encounter
    game, defender, caster = encounter([10] + [1]*5 + [20] + [1]*10)
    caster.controller = "player"
    caster.class_kit, caster.class_level = "sorcerer",5
    caster.proficiency_bonus = 3
    caster.spellcasting_ability, caster.charisma = "charisma",16
    caster.metamagic_choices = ["seeking"]
    caster.feature_uses["sorcery_points"] = 5
    caster.position.y = 3
    caster.spell_slots_3 = 1
    game._resolve_ability(caster,replace(get_ability("acid_arrow"),slot_level=3),[defender])
    first = game.pending_decision.id
    game.apply(DecideAction(decision_id=first,option_id="use_1"))
    assert game.pending_decision.label == "Seeking Spell"
    assert game.units[defender.id].hp == 100
    game.apply(DecideAction(decision_id=game.pending_decision.id,option_id="use"))
    caster,defender = game.units[caster.id],game.units[defender.id]
    assert defender.hp == 90 and not game.pending_decision
    assert defender.spell_slots_1 == 9 and not defender.reaction_available
    assert caster.spell_slots_3 == 0 and caster.feature_uses["sorcery_points"] == 4
    assert defender.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3
    assert not game.rng._rolls
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=first,option_id="use_1"))


def test_acid_next_turn_retains_rank_type_after_source_other_cast():
    game, actor, enemy = arena(rolls=[1,1,1])
    enemy.timed_spell_modifiers["acid_arrow"] = {"effective_rank":3,"damage_type":"cold"}
    enemy.damage_resistances = ["cold"]
    actor.metamagic_cast = {"spell":"fire_bolt", "damage_type":"fire"}
    actor.spell_modifiers["acid_arrow"] = {"effective_rank":2,"damage_type":"fire"}
    game._acid_arrow_tick(enemy, actor)
    assert enemy.hp == 199
    assert game.rng._rolls == []
    assert "acid_arrow" not in enemy.timed_spell_modifiers


def test_actual_individual_acid_next_turn_start_retains_then_end_deals_three_d4():
    game, actor, enemy = arena(rolls=[15] + [1]*5 + [1]*3)
    game._resolve_acid_arrow(actor,replace(get_ability("acid_arrow"),slot_level=3),enemy)
    assert enemy.hp == 195 and game.rng._rolls == [1,1,1]
    game.apply(SettleCombatAction())
    game.initiative_order = [actor.id,enemy.id]
    game._start_individual_turn(enemy)
    assert enemy.hp == 195 and game.rng._rolls == [1,1,1]
    assert enemy.timed_conditions["acid_arrow"] == 1
    assert enemy.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3
    game._end_individual_turn(enemy)
    assert enemy.hp == 192 and not game.rng._rolls
    assert "acid_arrow" not in enemy.timed_conditions
    assert "acid_arrow" not in enemy.timed_spell_modifiers


@pytest.mark.parametrize("rank", [True,"3",1,None])
def test_acid_invalid_retained_rank_refuses_before_roll_or_metadata_pop(rank):
    game, actor, enemy = arena(rolls=[])
    enemy.timed_spell_modifiers["acid_arrow"] = {"effective_rank":rank}
    before = enemy.model_dump(mode="json")
    with pytest.raises(ValueError):
        game._acid_arrow_tick(enemy, actor)
    assert enemy.model_dump(mode="json") == before


def test_flame_original_source_rank_later_magic_action_and_crit():
    game, actor, enemy = arena(rolls=[20] + [1] * 8)
    game._resolve_flame_blade(actor, replace(get_ability("flame_blade"), slot_level=3))
    assert actor.spell_modifiers["flame_blade"]["effective_rank"] == 3
    game._pending = None
    game._playback_queue = []
    actor.metamagic_cast = {"spell":"fire_bolt"}
    game._resolve_l2_ability(actor, get_ability("flame_blade_attack"), [enemy])
    assert enemy.hp == 189  # Eight critical source d6 plus actual Charisma3.
    assert game.rng._rolls == []


def test_spiritual_original_source_rank_initial_and_later_bonus():
    game, actor, enemy = arena("cleric", rolls=[15,1,2,15,3,4])
    game._resolve_spiritual_weapon(actor, replace(get_ability("spiritual_weapon"), slot_level=3), enemy)
    assert enemy.hp == 194
    assert actor.spell_modifiers["spiritual_weapon"]["effective_rank"] == 3
    game._pending = None
    game._playback_queue = []
    actor.bonus_available = True
    slots = (actor.spell_slots_1,actor.spell_slots_2,actor.spell_slots_3)
    actor.metamagic_cast = {"spell":"guiding_bolt"}
    game._resolve_spiritual_weapon(actor, get_ability("spiritual_weapon"), enemy)
    assert enemy.hp == 184 and not actor.bonus_available
    assert (actor.spell_slots_1,actor.spell_slots_2,actor.spell_slots_3) == slots
    assert game.rng._rolls == []


def test_aid_effective_three_nonstacking_upgrade_dead_guard_and_expiry():
    game, actor, _ = arena("cleric")
    target = actor.model_copy(deep=True, update={"id":"ally","hp":35,"hp_max":55,
        "position":Vec3(x=6,y=10,z=0),
        "feature_uses":{"aid_bonus":5}, "timed_conditions":{"aid":1},
        "conditions":["aid"]})
    dead = target.model_copy(deep=True, update={"id":"dead","dead":True,"hp":0,
        "position":Vec3(x=7,y=10,z=0)})
    game.units.update({target.id:target,dead.id:dead})
    before = (actor.model_dump(mode="json"), target.model_dump(mode="json"),
              dead.model_dump(mode="json"), list(game.rng._rolls))
    with pytest.raises(ValueError,match="living allies"):
        game._resolve_aid(actor, replace(get_ability("aid"), slot_level=3), [target,dead])
    assert (actor.model_dump(mode="json"), target.model_dump(mode="json"),
            dead.model_dump(mode="json"), list(game.rng._rolls)) == before
    game._resolve_aid(actor, replace(get_ability("aid"), slot_level=3), [target])
    assert (target.hp,target.hp_max,target.feature_uses["aid_bonus"]) == (40,60,10)
    assert (dead.hp,dead.hp_max,dead.dead) == (0,55,True)
    before = target.model_dump(mode="json")
    actor.action_available = True
    with pytest.raises(ValueError,match="No selected"):
        game._resolve_aid(actor, replace(get_ability("aid"), slot_level=3), [target])
    assert target.model_dump(mode="json") == before
    # All independent sources advance with elapsed game time, not actor timers.
    game._aid_elapsed(get_ability("aid").duration_rounds - 1)
    game._tick_timed_conditions("player",unit_id=target.id)
    assert target.timed_conditions["aid"] == 1 and target.hp_max == 60
    game._aid_elapsed(1)
    assert target.hp_max == 50 and target.hp == 30 and "aid_bonus" not in target.feature_uses


def test_aid_same_rank_duration_refresh_is_beneficial_but_not_fresh_hp():
    game, actor, _ = arena("cleric")
    actor.hp = 30
    actor.hp_max = 65
    actor.feature_uses["aid_bonus"] = 10
    actor.timed_conditions["aid"] = 1
    game._resolve_aid(actor, replace(get_ability("aid"),slot_level=3),[actor])
    assert (actor.hp,actor.hp_max,actor.feature_uses["aid_bonus"]) == (30,65,10)
    assert actor.timed_conditions["aid"] == get_ability("aid").duration_rounds


def test_actual_unit_json_durable_arena_copy_retains_rank_without_aliases():
    from adventure.resources import arena_copy, durable_copy
    game, actor, enemy = arena()
    actor.spell_modifiers["flame_blade"] = {"effective_rank":3,"damage_type":"cold"}
    actor.spell_modifiers["spiritual_weapon"] = {"effective_rank":3}
    actor.timed_spell_modifiers["acid_arrow"] = {"effective_rank":3,"damage_type":"cold"}
    decoded = Unit.model_validate_json(actor.model_dump_json())
    saved = durable_copy(decoded)
    placed = arena_copy(saved,enemy)
    assert game._l2_source_rank(placed,"flame_blade") == 3
    assert game._l2_source_rank(placed,"spiritual_weapon") == 3
    assert placed.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3
    placed.spell_modifiers["flame_blade"]["effective_rank"] = 2
    placed.timed_spell_modifiers["acid_arrow"]["effective_rank"] = 2
    assert saved.spell_modifiers["flame_blade"]["effective_rank"] == 3
    assert decoded.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3
    assert actor.timed_spell_modifiers["acid_arrow"]["effective_rank"] == 3


def test_ordinary_font_third_creation_and_conversion_exact_once_available_without_action():
    game, actor, _ = arena()
    game.apply(CastAction(unit_id=actor.id,ability_id="font_create_slot_3"))
    actor = game.units[actor.id]
    assert actor.spell_slots_3 == 3 and actor.feature_uses["sorcery_points"] == 0
    assert not actor.bonus_available and actor.action_available and actor.reaction_available
    game.apply(SettleCombatAction())
    game.units[actor.id].action_available = False  # Explicit synthetic exhausted Action context.
    game.apply(CastAction(unit_id=actor.id,ability_id="font_convert_slot_3"))
    actor = game.units[actor.id]
    assert actor.spell_slots_3 == 2 and actor.feature_uses["sorcery_points"] == 3
    assert not actor.bonus_available and not actor.action_available and actor.reaction_available


def test_ordinary_spiritual_source_three_later_bonus_preserves_ready_metamagic_without_slot():
    # Explicit diagnostic grant tests the shared source interface; this is not
    # evidence that Spiritual Weapon belongs to the earned Sorcerer selection.
    game, actor, enemy = arena("sorcerer",rolls=[15,1,2,15,3,4])
    actor.spell_slots_3 = 1
    game.apply(CastAction(unit_id=actor.id,ability_id="spiritual_weapon",target_id=enemy.id,slot_level=3))
    actor = game.units[actor.id]
    assert actor.spell_slots_3 == 0 and game.units[enemy.id].hp == 194
    assert actor.spell_modifiers["spiritual_weapon"]["effective_rank"] == 3
    game.apply(SettleCombatAction())
    actor.bonus_available = True  # Explicit later-turn diagnostic context.
    actor.metamagic_choices = ["extended"]
    actor.metamagic_readied = "extended"
    actor.feature_uses["sorcery_points"] = 0
    before = actor.feature_uses["sorcery_points"]
    game.apply(CastAction(unit_id=actor.id,ability_id="spiritual_weapon",target_id=enemy.id))
    actor = game.units[actor.id]
    assert game.units[enemy.id].hp == 184 and not actor.bonus_available
    assert actor.spell_slots_3 == 0 and actor.spell_slots_2 == 3
    assert actor.metamagic_readied == "extended" and actor.feature_uses["sorcery_points"] == before
    assert actor.spell_modifiers["spiritual_weapon"]["effective_rank"] == 3
    assert not game.rng._rolls
