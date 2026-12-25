"""Druid → Wild Shape and Animals → Rat, Wolf, Black Bear, rules/SRD_CC_v5.2.pdf."""
import pytest

from adventure.advancement import preview
from adventure.level_choices import apply_level_choices
from adventure.progression import apply_class_level
from adventure.resources import advance_level, arena_copy, durable_copy
from combat import attack_roll_preview
from game import GameSession, _hero
from models import AttackAction, CastAction, DecideAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.checks import check_bonus
from srd.dice import ScriptedRng
from srd.opportunity import opportunity_observers
from srd.wild_shape import known_forms


def arena(level=4):
    game = GameSession(rng=ScriptedRng([19, 17, 3] * 25))
    druid = _hero("druid", "Rowan", "cleric", (6, 6), "S", class_kit="druid")
    apply_class_level(druid, level)
    druid.wild_shape_forms = ["wolf", "rat", "black_bear"]
    foe = Unit(id="foe", name="Foe", kind="goblin_spear", controller="ai",
        position=Vec3(x=7, y=6), attack_name="Spear", damage_modifier=1,
        hp=30, hp_max=30)
    game.units = {unit.id: unit for unit in (druid, foe)}
    game.apply(SelectAction(unit_id=druid.id))
    return game, druid, foe


def offer(game, druid):
    return game.apply(CastAction(unit_id=druid.id, ability_id="wild_shape")).pending_decision


def transform(game, druid, form):
    decision = offer(game, druid)
    game.apply(DecideAction(decision_id=decision.id, option_id=form))
    game.apply(SettleCombatAction())


def test_rat_eligibility_and_atomic_choice():
    game, druid, foe = arena(level=2)
    decision = offer(game, druid)
    assert [option.id for option in decision.options] == ["wolf", "rat", "skip"]
    assert druid.bonus_available and druid.feature_uses["wild_shape"] == 2
    with pytest.raises(ValueError, match="offered options"):
        game.apply(DecideAction(decision_id=decision.id, option_id="black_bear"))
    assert druid.bonus_available and druid.feature_uses["wild_shape"] == 2
    game.apply(DecideAction(decision_id=decision.id, option_id="skip"))
    assert druid.bonus_available and druid.feature_uses["wild_shape"] == 2
    transform(game, druid, "rat")
    assert (druid.kind, druid.size, druid.speed_feet) == ("wild_shape_rat", "tiny", 20)
    assert (druid.damage_dice, druid.damage_modifier, druid.darkvision_feet) == (0, 1, 30)
    assert not druid.bonus_available and druid.feature_uses["wild_shape"] == 1
    assert not opportunity_observers(druid, (6, 6), (5, 6), game.units.values())
    game.apply(AttackAction(unit_id=druid.id, target_id=foe.id, attack_id="bite"))
    assert foe.hp == 29
    with pytest.raises(ValueError, match="no longer pending"):
        game.apply(DecideAction(decision_id=decision.id, option_id="rat"))


def test_switch_and_revert_retains_resources_and_original_body():
    game, druid, _ = arena()
    druid.temp_hp = 7
    druid.damage_resistances = ["poison"]
    before = druid.model_copy(deep=True)
    transform(game, druid, "rat")
    druid.bonus_available = True
    transform(game, druid, "black_bear")
    assert druid.hp == before.hp and druid.hp_max == before.hp_max
    assert druid.wisdom == before.wisdom and druid.creature_type == before.creature_type
    assert druid.temp_hp == 7 and druid.feature_uses["wild_shape"] == 0
    assert not druid.damage_resistances
    saved = Unit.model_validate_json(durable_copy(druid).model_dump_json())
    restored = arena_copy(saved, druid)
    assert restored.kind == "wild_shape_black_bear" and check_bonus(restored, "perception") >= 5
    game.units[druid.id] = restored
    game._set_timed(restored, "incapacitated", 1)
    assert not restored.wild_shape_backup and restored.kind == before.kind
    assert restored.armor_class == before.armor_class and restored.attack_name == before.attack_name
    assert restored.damage_resistances == ["poison"]
    assert restored.temp_hp == 7 and "incapacitated" in restored.conditions
    assert [form.id for form in known_forms(restored)] == ["wolf", "rat", "black_bear"]


def test_bear_gets_two_player_controlled_rends_per_action():
    game, druid, foe = arena()
    transform(game, druid, "black_bear")
    game.rng = ScriptedRng([19, 3, 19, 3])
    game.apply(AttackAction(unit_id=druid.id, target_id=foe.id, attack_id="rend"))
    game.apply(SettleCombatAction())
    assert not druid.action_available and game._remaining_attack_strikes(druid) == 1
    game.apply(AttackAction(unit_id=druid.id, target_id=foe.id, attack_id="rend"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(druid) == 0
    with pytest.raises(ValueError, match="Cannot attack"):
        game.apply(AttackAction(unit_id=druid.id, target_id=foe.id, attack_id="rend"))


def test_wolf_pack_tactics_and_prone_bite():
    game, druid, foe = arena()
    transform(game, druid, "wolf")
    wolf = druid
    ally = _hero("fighter", "Fighter", "fighter", (7, 7), "N")
    assert not attack_roll_preview(wolf, foe, game.units.values()).advantage
    game.units[ally.id] = ally
    assert attack_roll_preview(wolf, foe, game.units.values()).advantage
    game.apply(AttackAction(unit_id=wolf.id, target_id=foe.id, attack_id="bite"))
    assert "prone" in foe.conditions


def test_old_druid_can_learn_forms_without_spending_xp_or_recovering_uses():
    _, druid, _ = arena(level=2)
    druid.wild_shape_forms = None
    druid.feature_uses["wild_shape"] = 0
    assert "wild_shape_forms" not in druid.model_dump()
    assert [form.id for form in known_forms(druid)] == ["wolf"]
    review = preview(druid, 2, 300, 1, True)
    group = next(group for group in review.choices if group.id == "wild_shape_learn")
    assert group.options == ["Rat"] and group.optional and review.target_level == 2
    with pytest.raises(ValueError, match="eligible options"):
        apply_level_choices(druid, 2, {"wild_shape_learn": ["Black Bear"]})
    apply_level_choices(druid, 2, {"wild_shape_learn": group.options})
    assert druid.feature_uses["wild_shape"] == 0
    apply_level_choices(druid, 4, {"ability_score_improvement": ["Wisdom +2"]})
    advance_level(druid, 4)
    assert [form.id for form in known_forms(druid)] == ["wolf", "rat", "black_bear"]
    assert druid.feature_uses["wild_shape"] == 0
